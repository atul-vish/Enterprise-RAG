import uuid

from app.config import settings
from app.db import connection


def history(
    tenant: str,
    owner_sub: str,
    conversation_id: uuid.UUID,
):
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content, created_at
                FROM chat_messages
                WHERE tenant_id = %s
                  AND owner_sub = %s
                  AND conversation_id = %s
                ORDER BY id DESC
                LIMIT %s
            ) recent
            ORDER BY id ASC
            """,
            (
                tenant,
                owner_sub,
                conversation_id,
                settings().memory_turns * 2,
            ),
        ).fetchall()

    return rows


def save_turn(
    tenant: str,
    owner_sub: str,
    conversation_id: uuid.UUID,
    question: str,
    response: str,
):
    with connection() as conn:
        conn.execute(
            """
            INSERT INTO chat_messages(
                tenant_id,
                owner_sub,
                conversation_id,
                role,
                content
            )
            VALUES
                (%s, %s, %s, 'user', %s),
                (%s, %s, %s, 'assistant', %s)
            """,
            (
                tenant,
                owner_sub,
                conversation_id,
                question,
                tenant,
                owner_sub,
                conversation_id,
                response,
            ),
        )


def list_messages(
    tenant: str,
    owner_sub: str,
    conversation_id: uuid.UUID,
):
    with connection() as conn:
        return conn.execute(
            """
            SELECT role, content, created_at
            FROM chat_messages
            WHERE tenant_id = %s
              AND owner_sub = %s
              AND conversation_id = %s
            ORDER BY id ASC
            LIMIT 100
            """,
            (tenant, owner_sub, conversation_id),
        ).fetchall()


def owned_by_other(tenant: str, owner_sub: str, conversation_id: uuid.UUID) -> bool:
    """True if this conversation holds messages belonging to someone else."""
    with connection() as conn:
        return bool(
            conn.execute(
                """
                SELECT 1 FROM chat_messages
                WHERE conversation_id = %s
                  AND NOT (tenant_id = %s AND owner_sub = %s)
                LIMIT 1
                """,
                (conversation_id, tenant, owner_sub),
            ).fetchone()
        )
