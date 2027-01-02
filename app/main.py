import logging
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
)
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from groq import RateLimitError
from pydantic import BaseModel, Field

from app.approval_actions import (
    classify_approval_action,
    execute_approved_export,
    is_action_request,
)
from app.auth.dependencies import require_permission
from app.auth.roles import Role
from app.auth.session import (
    SESSION_COOKIE,
    clear_failures,
    make_token,
    new_guest_id,
    record_failure,
    session_seconds,
    too_many_attempts,
    verify_credentials,
)
from app.aws import client
from app.config import settings
from app.db import audit, connection
from app.demo_context import DEMO_TENANT, SUBJECTS, Principal, principal, subject_for
from app.guardrails import classify_input
from app.memory import history, list_messages, owned_by_other, save_turn
from app.embeddings import embed_query
from app.vector import index, indexed_documents
from app.observability import initialize
from app.rag import chat
from worker.ingest import process_s3_key

initialize()


BASE = Path(__file__).resolve().parent
def warm_up():
    """Load the embedding model and connect to Pinecone before the first question."""
    try:
        embed_query("warm up")
        index()
    except Exception:
        logging.getLogger(__name__).warning("Warm-up failed", exc_info=True)


@asynccontextmanager
async def lifespan(_app):
    threading.Thread(target=warm_up, daemon=True).start()  # never delays startup
    yield


# No public API docs or schema: they list every route and field.
app = FastAPI(
    title="Enterprise RAG",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # The default reply repeats the input (passwords too) and the field schema.
    message = (
        "Questions need 3 to 2000 characters."
        if request.url.path == "/api/chat"
        else "Invalid request. Please check what you entered."
    )
    return JSONResponse({"detail": message}, status_code=422)


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception):
    # The traceback still goes to the server log.
    return JSONResponse(
        {"detail": "Something went wrong. Please try again."}, status_code=500
    )

app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


# -------------------------------------------------------------------
# Request models
# -------------------------------------------------------------------


class Upload(BaseModel):
    filename: str = Field(min_length=1, max_length=180)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: uuid.UUID | None = None


class Feedback(BaseModel):
    document_id: str | None = None
    rating: int = Field(ge=-1, le=1)
    note: str = Field(default="", max_length=500)


class LoginRequest(BaseModel):
    role: Role
    user_id: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)


class CompleteUpload(BaseModel):
    document_id: uuid.UUID


class ApprovalDecision(BaseModel):
    approve: bool


# -------------------------------------------------------------------
# Demo role selection and identity context
# -------------------------------------------------------------------


def _audit_login(actor: str, action: str, detail: dict) -> None:
    # A database problem must never block or crash the login response.
    try:
        with connection() as conn:
            audit(conn, actor, DEMO_TENANT, action, detail)
    except Exception:
        pass


def client_ip(request: Request) -> str:
    """The visitor's address. Behind Vercel and Render the socket address is a proxy."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return forwarded or (request.client.host if request.client else "unknown")


@app.post("/api/auth/login")
def login(
    body: LoginRequest,
    response: Response,
    request: Request,
    background: BackgroundTasks,
):
    if not settings().session_secret:
        raise HTTPException(503, "Login is not configured on the server.")

    key = f"{client_ip(request)}|{body.role.value}|{body.user_id.strip().lower()}"
    # Second cap per role, for guessing spread over many (or faked) addresses.
    account = f"account|{body.role.value}"

    if too_many_attempts(key) or too_many_attempts(account, limit=30, window=900):
        raise HTTPException(
            429,
            "Too many failed attempts. Try again in a few minutes.",
        )

    if not verify_credentials(body.role, body.user_id, body.password):
        record_failure(key)
        record_failure(account, window=900)
        _audit_login(
            "anonymous",
            "login_failed",
            {"role": body.role.value},
        )
        raise HTTPException(401, "Incorrect ID or password.")

    clear_failures(key)
    user_id = body.user_id.strip()

    response.set_cookie(
        key=SESSION_COOKIE,
        value=make_token(body.role, user_id),
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=session_seconds(body.role),
        path="/",
    )

    # Written after the reply is sent, so sign-in never waits for the database.
    background.add_task(
        _audit_login,
        SUBJECTS[body.role],
        "login_success",
        {"role": body.role.value},
    )

    return {
        "role": body.role.value,
        "user_id": user_id,
        "subject": SUBJECTS[body.role],
        "message": "Signed in.",
    }


@app.post("/api/auth/guest")
def guest_login(
    response: Response, request: Request, background: BackgroundTasks
):
    if not settings().session_secret:
        raise HTTPException(503, "Login is not configured on the server.")

    key = f"guest|{client_ip(request)}"

    # Guests need no password, so cap how many sessions one address can open.
    if too_many_attempts(key, limit=20, window=600):
        raise HTTPException(
            429,
            "Too many guest sessions from this address. Try again later.",
        )

    record_failure(key, window=600)
    guest_id = new_guest_id()

    response.set_cookie(
        key=SESSION_COOKIE,
        value=make_token(Role.GUEST, guest_id),
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="lax",
        max_age=session_seconds(Role.GUEST),
        path="/",
    )

    background.add_task(
        _audit_login,
        subject_for(Role.GUEST, guest_id),
        "login_guest",
        {"role": Role.GUEST.value},
    )

    return {
        "role": Role.GUEST.value,
        "user_id": guest_id,
        "subject": subject_for(Role.GUEST, guest_id),
        "message": "Signed in as guest.",
    }


@app.post("/api/demo/logout")
def logout(response: Response):
    response.delete_cookie(key=SESSION_COOKIE, path="/")
    return {"message": "Signed out."}


@app.get("/api/demo/context")
def demo_context(
    p: Principal = Depends(principal),
):
    return {
        "role": p.role.value,
        "user_id": p.user_id,
        "subject": p.subject,
        "tenant": p.tenant,
        "is_demo": True,
        "role_selected": True,
    }


# -------------------------------------------------------------------
# Application and health endpoints
# -------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "region": settings().aws_region,
            "mode": "single-workspace demo",
        },
    )


@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready():
    try:
        with connection() as conn:
            conn.execute("SELECT 1").fetchone()

        return {"status": "ready"}

    except Exception as exc:
        raise HTTPException(
            503,
            "Service unavailable",
        ) from exc


# -------------------------------------------------------------------
# Document management
# -------------------------------------------------------------------


@app.post("/api/documents/uploads")
def create_upload(
    body: Upload,
    p: Principal = Depends(require_permission("documents.manage")),
):
    suffix = Path(body.filename).suffix.lower()

    if suffix not in {".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(
            400,
            "Allowed types: PDF, DOCX, TXT, MD",
        )

    doc_id = str(uuid.uuid4())
    key = f"tenants/{p.tenant}/incoming/{doc_id}/v1{suffix}"

    with connection() as conn:
        conn.execute(
            """
            INSERT INTO documents(
                id,
                tenant_id,
                title,
                owner_sub,
                allowed_groups,
                s3_key,
                status,
                current_version
            )
            VALUES (%s,%s,%s,%s,%s,%s,'pending',1)
            """,
            (
                doc_id,
                p.tenant,
                body.filename,
                p.subject,
                ["workspace"],
                key,
            ),
        )

        audit(
            conn,
            p.subject,
            p.tenant,
            "upload_requested",
            {"document_id": doc_id},
        )

    # Browser PUTs to S3; a separate completion request triggers ingestion.
    url = client("s3").generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings().s3_bucket,
            "Key": key,
            "ContentType": "application/octet-stream",
        },
        ExpiresIn=300,
    )

    return {
        "document_id": doc_id,
        "upload_url": url,
        "headers": {
            "Content-Type": "application/octet-stream",
        },
    }


@app.post("/api/documents/complete")
def complete_upload(
    body: CompleteUpload,
    p: Principal = Depends(require_permission("documents.manage")),
):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT s3_key, status
            FROM documents
            WHERE id = %s
              AND tenant_id = %s
            """,
            (body.document_id, p.tenant),
        ).fetchone()

    if not row:
        raise HTTPException(404, "Document not found")

    if row["status"] == "ready":
        return {"status": "ready"}

    if row["status"] == "processing":
        raise HTTPException(409, "Already processing")

    try:
        process_s3_key(row["s3_key"])

    except Exception as exc:
        raise HTTPException(
            502,
            "Ingestion failed. Check server logs and document status.",
        ) from exc

    return {"status": "ready"}


@app.get("/api/documents")
def documents(
    p: Principal = Depends(require_permission("documents.read")),
):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                title,
                status,
                current_version,
                created_at,
                allowed_groups
            FROM documents
            WHERE tenant_id = %s
              AND (
                  allowed_groups && %s::text[]
                  OR owner_sub = %s
              )
            ORDER BY created_at DESC
            LIMIT 100
            """,
            (
                p.tenant,
                list(p.groups),
                p.subject,
            ),
        ).fetchall()

    # Policies loaded by the ingest script exist only in the search index, and
    # failed or unfinished uploads only in the database, so show both.
    indexed = indexed_documents(p.tenant, p.groups, p.subject)
    known = {d["id"] for d in indexed}
    others = [
        {
            "id": str(r["id"]),
            "title": r["title"],
            "version": str(r["current_version"]),
            "status": r["status"],
            "date": r["created_at"].date().isoformat() if r["created_at"] else None,
            "chunks": 0,
        }
        for r in rows
        if str(r["id"]) not in known
    ]

    return {"documents": others + indexed}


# -------------------------------------------------------------------
# AI chat and conversation memory
# -------------------------------------------------------------------


def require_own_conversation(p: Principal, conversation_id: uuid.UUID) -> None:
    if owned_by_other(p.tenant, p.subject, conversation_id):
        raise HTTPException(403, "You don't have access to this conversation.")


@app.post("/api/chat")
def ask(
    body: Ask,
    background: BackgroundTasks,
    p: Principal = Depends(require_permission("chat")),
):
    reason = classify_input(body.question)

    if reason:
        # Returned, not raised, so the audit record is written after the reply.
        background.add_task(
            _audit_login, p.subject, "guardrail_input_blocked", {"reason": reason}
        )
        return JSONResponse(
            {"detail": f"Input guardrail blocked this request ({reason})."},
            status_code=400,
            background=background,
        )

    risky = is_action_request(body.question)

    if risky and p.role == Role.GUEST:
        return {
            "answer": (
                "Guests can't request deletions, exports or updates. "
                "Sign in as an employee to raise a request."
            ),
            "sources": [],
            "status": "not_permitted",
        }

    if settings().hitl_enabled and risky:
        with connection() as conn:
            action_type = classify_approval_action(body.question)

            row = conn.execute(
                """
                INSERT INTO approvals(
                    tenant_id,
                    requester,
                    question,
                    status,
                    action_type
                )
                VALUES (%s,%s,%s,%s,%s)
                RETURNING id
                """,
                (
                    p.tenant,
                    p.subject,
                    body.question,
                    "pending",
                    action_type,
                ),
            ).fetchone()

            audit(
                conn,
                p.subject,
                p.tenant,
                "approval_requested",
                {"id": str(row["id"])},
            )

        return {
            "answer": (
                "This request requires administrator approval "
                "before any action. Open the Approvals tab to review it."
            ),
            "sources": [],
            "status": "pending_approval",
            "approval_id": str(row["id"]),
        }

    conversation_id = body.conversation_id or uuid.uuid4()

    # A new conversation has no history, so skip that database round trip.
    prior = (
        history(p.tenant, p.subject, conversation_id) if body.conversation_id else []
    )
    if body.conversation_id and not prior:
        require_own_conversation(p, conversation_id)

    try:
        result = chat(p, body.question, prior)
    except RateLimitError as exc:
        raise HTTPException(
            429,
            "The demo has reached its AI model usage limit. Please try again later.",
        ) from exc

    # Saved after the reply is sent, so the user doesn't wait for the database.
    background.add_task(
        save_turn,
        p.tenant,
        p.subject,
        conversation_id,
        body.question,
        result["answer"],
    )

    if (
        result.get("answer")
        == "The response was blocked by the sensitive-data output guardrail."
    ):
        with connection() as conn:
            audit(
                conn,
                p.subject,
                p.tenant,
                "guardrail_output_blocked",
                {"conversation_id": str(conversation_id)},
            )

        result["status"] = "guardrail_blocked"
        result["sources"] = []

    return {
        **result,
        "conversation_id": str(conversation_id),
    }


@app.get("/api/conversations/{conversation_id}/messages")
def conversation_messages(
    conversation_id: uuid.UUID,
    p: Principal = Depends(require_permission("chat")),
):
    messages = list_messages(p.tenant, p.subject, conversation_id)
    if not messages:
        require_own_conversation(p, conversation_id)

    return {
        "conversation_id": str(conversation_id),
        "messages": messages,
    }


# -------------------------------------------------------------------
# Feedback
# -------------------------------------------------------------------


@app.post("/api/feedback")
def feedback(
    body: Feedback,
    p: Principal = Depends(require_permission("feedback.submit")),
):
    with connection() as conn:
        conn.execute(
            """
            INSERT INTO feedback(
                tenant_id,
                actor,
                rating,
                note
            )
            VALUES (%s,%s,%s,%s)
            """,
            (
                p.tenant,
                p.subject,
                body.rating,
                body.note,
            ),
        )

    return {"saved": True}


# -------------------------------------------------------------------
# Executive metrics
# -------------------------------------------------------------------


@app.get("/api/admin/metrics")
def metrics(
    p: Principal = Depends(require_permission("metrics.read")),
):
    with connection() as conn:
        docs = conn.execute(
            """
            SELECT status, count(*) AS total
            FROM documents
            WHERE tenant_id = %s
            GROUP BY status
            """,
            (p.tenant,),
        ).fetchall()

        fb = conn.execute(
            """
            SELECT rating, count(*) AS total
            FROM feedback
            WHERE tenant_id = %s
            GROUP BY rating
            """,
            (p.tenant,),
        ).fetchall()

    return {
        "documents": docs,
        "feedback": fb,
    }


# -------------------------------------------------------------------
# Human-in-the-loop approval management
# -------------------------------------------------------------------


@app.get("/api/approvals")
def list_approvals(
    p: Principal = Depends(require_permission("approvals.review")),
):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                requester,
                question,
                status,
                action_type,
                execution_status,
                execution_error,
                reviewer,
                created_at,
                reviewed_at
            FROM approvals
            WHERE tenant_id = %s
            ORDER BY created_at DESC
            LIMIT 100
            """,
            (p.tenant,),
        ).fetchall()

    return {"approvals": rows}


@app.post("/api/approvals/{approval_id}/decision")
def decide(
    approval_id: uuid.UUID,
    body: ApprovalDecision,
    p: Principal = Depends(require_permission("approvals.decide")),
):
    decision = "approved" if body.approve else "rejected"

    with connection() as conn:
        row = conn.execute(
            """
            UPDATE approvals
            SET status = %s,
                reviewer = %s,
                reviewed_at = now(),
                execution_status = %s,
                execution_error = %s
            WHERE id = %s
              AND tenant_id = %s
              AND status = 'pending'
            RETURNING id, requester, action_type
            """,
            (
                decision,
                p.subject,
                "not_started" if body.approve else "not_executable",
                None if body.approve else "Rejected by administrator.",
                approval_id,
                p.tenant,
            ),
        ).fetchone()

        if not row:
            raise HTTPException(
                404,
                "Pending approval not found",
            )

        audit(
            conn,
            p.subject,
            p.tenant,
            "approval_decided",
            {
                "id": str(approval_id),
                "approved": body.approve,
            },
        )

    if not body.approve:
        return {
            "status": "rejected",
            "execution_status": "not_executable",
            "executed": False,
        }

    result = execute_approved_export(
        approval_id=approval_id,
        tenant_id=p.tenant,
        requester=row["requester"],
        groups=p.groups,
    )

    return {
        "status": "approved",
        "execution_status": result["execution_status"],
        "executed": result["execution_status"] == "succeeded",
        "message": result.get("execution_error"),
    }


# -------------------------------------------------------------------
# Requester's own approval status
# -------------------------------------------------------------------


@app.get("/api/approvals/mine")
def list_my_approvals(
    p: Principal = Depends(require_permission("approvals.read_own")),
):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT
                id,
                question,
                status,
                action_type,
                execution_status,
                execution_error,
                created_at,
                reviewed_at
            FROM approvals
            WHERE tenant_id = %s
              AND requester = %s
            ORDER BY created_at DESC
            LIMIT 100
            """,
            (
                p.tenant,
                p.subject,
            ),
        ).fetchall()

    return {"approvals": rows}


@app.get("/api/approvals/{approval_id}")
def approval_status(
    approval_id: uuid.UUID,
    p: Principal = Depends(require_permission("approvals.read_own")),
):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT
                id,
                requester,
                status,
                action_type,
                execution_status,
                execution_error,
                execution_result
            FROM approvals
            WHERE id = %s
              AND tenant_id = %s
              AND requester = %s
            """,
            (
                approval_id,
                p.tenant,
                p.subject,
            ),
        ).fetchone()

        if not row:
            if conn.execute(
                "SELECT 1 FROM approvals WHERE id = %s", (approval_id,)
            ).fetchone():
                raise HTTPException(403, "You don't have access to this request.")
            raise HTTPException(
                404,
                "Approval not found",
            )

        response = {
            "id": str(row["id"]),
            "status": row["status"],
            "action_type": row["action_type"],
            "execution_status": row["execution_status"],
            "execution_error": row["execution_error"],
            "download_url": None,
            "document": None,
        }

        if (
            row["status"] != "approved"
            or row["action_type"] != "document_export"
            or row["execution_status"] != "succeeded"
        ):
            return response

        metadata = row["execution_result"] or {}

        document = conn.execute(
            """
            SELECT
                id,
                title,
                s3_key,
                current_version
            FROM documents
            WHERE id = %s
              AND tenant_id = %s
              AND status = 'ready'
              AND s3_key = %s
              AND current_version = %s
              AND (
                  allowed_groups && %s::text[]
                  OR owner_sub = %s
              )
            """,
            (
                metadata.get("document_id"),
                p.tenant,
                metadata.get("s3_key"),
                metadata.get("version"),
                list(p.groups),
                p.subject,
            ),
        ).fetchone()

    if not document:
        response["execution_status"] = "document_unavailable"
        response["execution_error"] = (
            "The exported document is no longer available to this requester."
        )
        return response

    safe_filename = (
        Path(document["title"])
        .name.replace('"', "")
        .replace("\r", "")
        .replace("\n", "")
    )

    try:
        download_url = client("s3").generate_presigned_url(
            "get_object",
            Params={
                "Bucket": settings().s3_bucket,
                "Key": document["s3_key"],
                "ResponseContentDisposition": (
                    f'attachment; filename="{safe_filename}"'
                ),
            },
            ExpiresIn=300,
        )

    except Exception as exc:
        raise HTTPException(
            502,
            "Could not generate the document download link.",
        ) from exc

    response["download_url"] = download_url

    response["document"] = {
        "id": str(document["id"]),
        "title": document["title"],
        "version": document["current_version"],
    }

    return response


# -------------------------------------------------------------------
# Executive guardrail metrics
# -------------------------------------------------------------------


@app.get("/api/admin/guardrails")
def guardrail_metrics(
    p: Principal = Depends(require_permission("guardrails.read")),
):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT action, count(*) AS total
            FROM audit_events
            WHERE tenant_id = %s
              AND action IN (
                  'guardrail_input_blocked',
                  'guardrail_output_blocked'
              )
            GROUP BY action
            ORDER BY action
            """,
            (p.tenant,),
        ).fetchall()

    return {
        "events": rows,
        "mode": "deterministic_demo",
        "managed_bedrock_guardrails": False,
    }
