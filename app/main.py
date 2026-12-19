import uuid
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from app.observability import initialize
from app.demo_context import principal, Principal
from app.aws import client
from app.config import settings
from app.db import connection, audit
from app.approval_actions import classify_approval_action, execute_approved_export
from app.rag import chat
from app.guardrails import classify_input
from app.memory import history, save_turn, list_messages
from worker.ingest import process_s3_key

initialize()


BASE = Path(__file__).resolve().parent
app = FastAPI(title="Atlas Enterprise RAG", docs_url="/api/docs")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
templates = Jinja2Templates(directory=BASE / "templates")


class Upload(BaseModel):
    filename: str = Field(min_length=1, max_length=180)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: uuid.UUID | None = None


class Feedback(BaseModel):
    document_id: str | None = None
    rating: int = Field(ge=-1, le=1)
    note: str = Field(default="", max_length=500)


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
        raise HTTPException(503, "Database unavailable") from exc


@app.post("/api/documents/uploads")
def create_upload(body: Upload, p: Principal = Depends(principal)):
    suffix = Path(body.filename).suffix.lower()
    if suffix not in {".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(400, "Allowed types: PDF, DOCX, TXT, MD")
    doc_id = str(uuid.uuid4())
    key = f"tenants/{p.tenant}/incoming/{doc_id}/v1{suffix}"
    with connection() as conn:
        conn.execute(
            """INSERT INTO documents(id,tenant_id,title,owner_sub,allowed_groups,s3_key,status,current_version)
                        VALUES (%s,%s,%s,%s,%s,%s,'pending',1)""",
            (doc_id, p.tenant, body.filename, p.subject, ["workspace"], key),
        )
        audit(conn, p.subject, p.tenant, "upload_requested", {"document_id": doc_id})
    # Browser PUTs to S3; a separate completion request triggers synchronous ingestion.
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
        "headers": {"Content-Type": "application/octet-stream"},
    }


class CompleteUpload(BaseModel):
    document_id: uuid.UUID


@app.post("/api/documents/complete")
def complete_upload(body: CompleteUpload, p: Principal = Depends(principal)):
    with connection() as conn:
        row = conn.execute(
            """SELECT s3_key,status FROM documents WHERE id=%s AND tenant_id=%s""",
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
            502, "Ingestion failed. Check server logs and document status."
        ) from exc
    return {"status": "ready"}


@app.get("/api/documents")
def documents(p: Principal = Depends(principal)):
    with connection() as conn:
        rows = conn.execute(
            """SELECT id,title,status,current_version,created_at,allowed_groups FROM documents
            WHERE tenant_id=%s AND (allowed_groups && %s::text[] OR owner_sub=%s)
            ORDER BY created_at DESC LIMIT 100""",
            (p.tenant, list(p.groups), p.subject),
        ).fetchall()
    return {"documents": rows}


@app.post("/api/chat")
def ask(body: Ask, p: Principal = Depends(principal)):
    reason = classify_input(body.question)
    if reason:
        with connection() as conn:
            audit(
                conn, p.subject, p.tenant, "guardrail_input_blocked", {"reason": reason}
            )
        raise HTTPException(400, f"Input guardrail blocked this request ({reason}).")
    if settings().hitl_enabled and any(
        x in body.question.lower()
        for x in ("delete", "export", "send to", "update policy")
    ):
        with connection() as conn:
            action_type = classify_approval_action(body.question)
            row = conn.execute(
                """INSERT INTO approvals
                (tenant_id,requester,question,status,action_type)
                VALUES (%s,%s,%s,%s,%s) RETURNING id""",
                (p.tenant, p.subject, body.question, "pending", action_type),
            ).fetchone()
            audit(
                conn, p.subject, p.tenant, "approval_requested", {"id": str(row["id"])}
            )
        return {
            "answer": "This request requires administrator approval before any action. Open the Approvals tab to review it.",
            "sources": [],
            "status": "pending_approval",
            "approval_id": str(row["id"]),
        }
    conversation_id = body.conversation_id or uuid.uuid4()
    prior = history(p.tenant, conversation_id)
    result = chat(p, body.question, prior)
    save_turn(p.tenant, conversation_id, body.question, result["answer"])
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
    return {**result, "conversation_id": str(conversation_id)}


@app.get("/api/conversations/{conversation_id}/messages")
def conversation_messages(
    conversation_id: uuid.UUID, p: Principal = Depends(principal)
):
    return {
        "conversation_id": str(conversation_id),
        "messages": list_messages(p.tenant, conversation_id),
    }


@app.post("/api/feedback")
def feedback(body: Feedback, p: Principal = Depends(principal)):
    with connection() as conn:
        conn.execute(
            "INSERT INTO feedback(tenant_id,actor,rating,note) VALUES (%s,%s,%s,%s)",
            (p.tenant, p.subject, body.rating, body.note),
        )
    return {"saved": True}


@app.get("/api/admin/metrics")
def metrics(p: Principal = Depends(principal)):
    with connection() as conn:
        docs = conn.execute(
            "SELECT status,count(*) AS total FROM documents WHERE tenant_id=%s GROUP BY status",
            (p.tenant,),
        ).fetchall()
        fb = conn.execute(
            "SELECT rating,count(*) AS total FROM feedback WHERE tenant_id=%s GROUP BY rating",
            (p.tenant,),
        ).fetchall()
    return {"documents": docs, "feedback": fb}


class ApprovalDecision(BaseModel):
    approve: bool


@app.get("/api/approvals")
def list_approvals(p: Principal = Depends(principal)):
    if not p.admin:
        raise HTTPException(403, "Admin only")

    with connection() as conn:
        rows = conn.execute(
            """
            SELECT id, requester, question, status, action_type,
                   execution_status, execution_error,
                   reviewer, created_at, reviewed_at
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
    p: Principal = Depends(principal),
):
    if not p.admin:
        raise HTTPException(403, "Admin only")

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
            raise HTTPException(404, "Pending approval not found")

        audit(
            conn,
            p.subject,
            p.tenant,
            "approval_decided",
            {"id": str(approval_id), "approved": body.approve},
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


@app.get("/api/approvals/{approval_id}")
def approval_status(
    approval_id: uuid.UUID,
    p: Principal = Depends(principal),
):
    with connection() as conn:
        row = conn.execute(
            """
            SELECT id, requester, status, action_type,
                   execution_status, execution_error, execution_result
            FROM approvals
            WHERE id = %s
              AND tenant_id = %s
              AND requester = %s
            """,
            (approval_id, p.tenant, p.subject),
        ).fetchone()

        if not row:
            raise HTTPException(404, "Approval not found")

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
            SELECT id, title, s3_key, current_version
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
        Path(document["title"]).name
        .replace('"', "")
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
            502, "Could not generate the document download link."
        ) from exc

    response["download_url"] = download_url
    response["document"] = {
        "id": str(document["id"]),
        "title": document["title"],
        "version": document["current_version"],
    }

    return response


@app.get("/api/admin/guardrails")
def guardrail_metrics(p: Principal = Depends(principal)):
    if not p.admin:
        raise HTTPException(403, "Admin only")
    with connection() as conn:
        rows = conn.execute(
            """SELECT action,count(*) AS total FROM audit_events
            WHERE tenant_id=%s AND action IN ('guardrail_input_blocked','guardrail_output_blocked')
            GROUP BY action ORDER BY action""",
            (p.tenant,),
        ).fetchall()
    return {
        "events": rows,
        "mode": "deterministic_demo",
        "managed_bedrock_guardrails": False,
    }
