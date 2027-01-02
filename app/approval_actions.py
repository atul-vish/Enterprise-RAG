import re
import uuid

from psycopg.types.json import Jsonb

from app.aws import client
from app.config import settings
from app.db import audit, connection

UNSAFE_ACTION_TERMS = (
    "delete",
    "remove",
    "update",
    "modify",
    "send",
    "share",
    "email",
    "transfer",
    "upload",
)

NEGATED_EXPORT = re.compile(
    r"\b(?:do\s+not|don't|never|shouldn't|mustn't)\s+"
    r"(?:export|download)\b",
    re.IGNORECASE,
)


# A command or "can you ..." request, not a question that only mentions the verb.
ACTION_REQUEST = re.compile(
    r"(?:^|[.!?;,]|\b(?:and|then)\b)\s*"
    r"(?:(?:please|kindly)\s+)?"
    r"(?:(?:(?:can|could|would|will)\s+you|i\s+(?:need|want|would\s+like)(?:\s+you)?\s+to"
    r"|i'd\s+like(?:\s+you)?\s+to)\s+)?"
    r"(?:(?:please|kindly)\s+)?"
    r"(?:delete|export(?!\s+(?:of|controls?|rules|polic))"
    r"|send\b[^.?!]*\bto|update\b[^.?!]*\bpolicy)\b",
    re.IGNORECASE,
)


def is_action_request(question: str) -> bool:
    """True when the user asks for something to be done, so it needs approval."""
    return bool(ACTION_REQUEST.search(" ".join(question.split())))


def classify_approval_action(question: str) -> str:
    """Permit only explicit requests to export a handbook."""
    text = " ".join(question.lower().split())

    if not text or NEGATED_EXPORT.search(text):
        return "unsupported_action"

    if any(re.search(rf"\b{term}\b", text) for term in UNSAFE_ACTION_TERMS):
        return "unsupported_action"

    explicit_request = re.match(
        r"^(?:"
        r"(?:(?:please|kindly)\s+)?export\b"
        r"|(?:can|could|would)\s+you\s+export\b"
        r"|i\s+(?:need|want)\s+you\s+to\s+export\b"
        r"|i'd\s+like\s+you\s+to\s+export\b"
        r")",
        text,
    )

    has_handbook_target = bool(re.search(r"\bhandbook\b", text))

    if explicit_request and has_handbook_target:
        return "document_export"

    return "unsupported_action"


def execute_approved_export(
    approval_id: uuid.UUID,
    tenant_id: str,
    requester: str,
    groups: tuple[str, ...],
) -> dict:
    """Execute one approved handbook export, at most once."""

    # Read and validate the approval before attempting execution.
    with connection() as conn:
        approval = conn.execute(
            """
            SELECT id, requester, question, status, action_type,
                   execution_status
            FROM approvals
            WHERE id = %s AND tenant_id = %s
            """,
            (approval_id, tenant_id),
        ).fetchone()

        if not approval:
            return {"execution_status": "not_executable"}

        if approval["status"] != "approved":
            return {"execution_status": "not_executable"}

        if approval["requester"] != requester:
            return {"execution_status": "not_executable"}

        if (
            approval["action_type"] != "document_export"
            or classify_approval_action(approval["question"]) != "document_export"
        ):
            conn.execute(
                """
                UPDATE approvals
                SET execution_status = 'not_executable',
                    execution_error = 'Unsupported action.'
                WHERE id = %s AND tenant_id = %s
                  AND execution_status = 'not_started'
                """,
                (approval_id, tenant_id),
            )
            return {"execution_status": "not_executable"}

        if approval["execution_status"] != "not_started":
            return {
                "execution_status": approval["execution_status"]
            }

        documents = conn.execute(
            """
            SELECT id, title, s3_key, current_version
            FROM documents
            WHERE tenant_id = %s
              AND status = 'ready'
              AND title ILIKE '%%handbook%%'
              AND (
                  allowed_groups && %s::text[]
                  OR owner_sub = %s
              )
            ORDER BY created_at DESC
            """,
            (tenant_id, list(groups), requester),
        ).fetchall()

        if len(documents) != 1:
            conn.execute(
                """
                UPDATE approvals
                SET execution_status = 'failed',
                    execution_error = %s,
                    executed_at = now()
                WHERE id = %s AND tenant_id = %s
                  AND execution_status = 'not_started'
                """,
                (
                    "No unique accessible ready handbook was found.",
                    approval_id,
                    tenant_id,
                ),
            )
            audit(
                conn,
                requester,
                tenant_id,
                "approval_export_failed",
                {"id": str(approval_id), "reason": "document_not_unique"},
            )
            return {"execution_status": "failed"}

        document = documents[0]

        # Atomic claim: only one worker can change not_started to running.
        claimed = conn.execute(
            """
            UPDATE approvals
            SET execution_status = 'running',
                execution_error = NULL
            WHERE id = %s
              AND tenant_id = %s
              AND requester = %s
              AND status = 'approved'
              AND action_type = 'document_export'
              AND execution_status = 'not_started'
            RETURNING id
            """,
            (approval_id, tenant_id, requester),
        ).fetchone()

        if not claimed:
            return {"execution_status": "already_claimed"}

    # Verify that the referenced S3 object exists.
    try:
        client("s3").head_object(
            Bucket=settings().s3_bucket,
            Key=document["s3_key"],
        )
    except Exception:
        with connection() as conn:
            conn.execute(
                """
                UPDATE approvals
                SET execution_status = 'failed',
                    execution_error = 'The export document could not be verified in storage.',
                    executed_at = now()
                WHERE id = %s AND tenant_id = %s
                  AND execution_status = 'running'
                """,
                (approval_id, tenant_id),
            )
            audit(
                conn,
                requester,
                tenant_id,
                "approval_export_failed",
                {"id": str(approval_id), "reason": "storage_verification_failed"},
            )

        return {"execution_status": "failed"}

    # Persist metadata only. Never persist an expiring download URL.
    metadata = {
        "document_id": str(document["id"]),
        "title": document["title"],
        "s3_key": document["s3_key"],
        "version": document["current_version"],
    }

    with connection() as conn:
        conn.execute(
            """
            UPDATE approvals
            SET execution_status = 'succeeded',
                execution_result = %s,
                execution_error = NULL,
                executed_at = now()
            WHERE id = %s AND tenant_id = %s
              AND execution_status = 'running'
            """,
            (Jsonb(metadata), approval_id, tenant_id),
        )
        audit(
            conn,
            requester,
            tenant_id,
            "approval_export_succeeded",
            {"id": str(approval_id), "document_id": str(document["id"])},
        )

    return {
        "execution_status": "succeeded",
        "document": metadata,
    }




