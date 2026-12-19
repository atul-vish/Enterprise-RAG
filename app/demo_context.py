from dataclasses import dataclass

from fastapi import HTTPException, Request

from app.auth.roles import Role
from app.auth.session import SESSION_COOKIE, read_token
from app.config import settings


DEMO_TENANT = "demo-workspace"
DEMO_GROUPS = ("workspace",)

SUBJECTS = {
    Role.EMPLOYEE_GUEST: "demo-employee-guest",
    Role.SENIOR_EXECUTIVE: "demo-senior-executive",
}


def subject_for(role: Role, user_id: str = "") -> str:
    """Guests each get their own subject so their chats stay private."""
    if role == Role.GUEST:
        return f"guest-{user_id}"
    return SUBJECTS[role]


def groups_for(role: Role) -> tuple[str, ...]:
    if role == Role.GUEST:
        groups = tuple(
            g.strip() for g in settings().guest_groups.split(",") if g.strip()
        )
        return groups or ("guest",)
    return DEMO_GROUPS


@dataclass(frozen=True)
class Principal:
    subject: str
    tenant: str
    groups: tuple[str, ...]
    role: Role
    user_id: str = ""

    @property
    def admin(self) -> bool:
        """Compatibility property for existing admin checks."""
        return self.role == Role.SENIOR_EXECUTIVE


def principal(request: Request) -> Principal:
    session = read_token(request.cookies.get(SESSION_COOKIE))

    if not session:
        raise HTTPException(401, "Sign in required.")

    role, user_id = session

    return Principal(
        subject=subject_for(role, user_id),
        tenant=DEMO_TENANT,
        groups=groups_for(role),
        role=role,
        user_id=user_id,
    )
