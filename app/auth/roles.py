from enum import Enum


class Role(str, Enum):
    EMPLOYEE_GUEST = "employee_guest"
    SENIOR_EXECUTIVE = "senior_executive"
    GUEST = "guest"


_EMPLOYEE = frozenset(
    {
        "chat",
        "feedback.submit",
        "approvals.submit",
        "approvals.read_own",
    }
)

# Guests are public visitors: chat and feedback only. No documents, no approvals.
_GUEST = frozenset({"chat", "feedback.submit"})

_EXECUTIVE = _EMPLOYEE | frozenset(
    {
        "documents.read",
        "documents.manage",
        "metrics.read",
        "guardrails.read",
        "approvals.review",
        "approvals.decide",
    }
)

PERMISSIONS: dict[Role, frozenset[str]] = {
    Role.EMPLOYEE_GUEST: _EMPLOYEE,
    Role.SENIOR_EXECUTIVE: _EXECUTIVE,
    Role.GUEST: _GUEST,
}


def has_permission(role: Role, permission: str) -> bool:
    return permission in PERMISSIONS.get(role, frozenset())


ROLE_PERMISSIONS = PERMISSIONS
