from fastapi import Depends, HTTPException

from app.auth.roles import has_permission
from app.demo_context import Principal, principal


def require_permission(permission: str):
    """FastAPI dependency: allow the request only if the caller's role has `permission`."""

    def dependency(p: Principal = Depends(principal)) -> Principal:
        if not has_permission(p.role, permission):
            raise HTTPException(403, "Your role does not have access to this action.")
        return p

    return dependency
