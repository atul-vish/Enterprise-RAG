import base64
import hashlib
import hmac
import json
import secrets
import time

from app.auth.roles import Role
from app.config import settings

SESSION_COOKIE = "atlas_session"
SESSION_SECONDS = 8 * 60 * 60
GUEST_SESSION_SECONDS = 2 * 60 * 60

# ---------------------------------------------------------------
# Credential check
# ---------------------------------------------------------------


def verify_credentials(role: Role, user_id: str, password: str) -> bool:
    """Check the ID and password for the chosen designation (constant time)."""
    s = settings()
    expected = {
        Role.EMPLOYEE_GUEST: (s.employee_id, s.employee_password),
        Role.SENIOR_EXECUTIVE: (s.executive_id, s.executive_password),
    }.get(role)
    if expected is None:  # guests have no password login
        return False
    expected_id, expected_password = expected
    if not expected_id or not expected_password:
        return False
    id_ok = hmac.compare_digest(user_id.strip().encode(), expected_id.encode())
    pw_ok = hmac.compare_digest(password.encode(), expected_password.encode())
    return id_ok and pw_ok


# ---------------------------------------------------------------
# Signed session cookie (cannot be forged without SESSION_SECRET)
# ---------------------------------------------------------------


def _sign(payload: str) -> str:
    key = settings().session_secret.encode()
    return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()


def new_guest_id() -> str:
    return "g" + secrets.token_hex(4)


def session_seconds(role: Role) -> int:
    return GUEST_SESSION_SECONDS if role == Role.GUEST else SESSION_SECONDS


def make_token(role: Role, user_id: str) -> str:
    body = json.dumps(
        {"r": role.value, "u": user_id, "e": int(time.time()) + session_seconds(role)}
    )
    payload = base64.urlsafe_b64encode(body.encode()).decode()
    return f"{payload}.{_sign(payload)}"


def read_token(token: str | None) -> tuple[Role, str] | None:
    """Return (role, user_id) for a valid, unexpired token, otherwise None."""
    if not token or not settings().session_secret or "." not in token:
        return None
    payload, _, signature = token.rpartition(".")
    if not hmac.compare_digest(signature, _sign(payload)):
        return None
    try:
        claims = json.loads(base64.urlsafe_b64decode(payload.encode()))
        if int(claims["e"]) < time.time():
            return None
        return Role(claims["r"]), str(claims["u"])
    except Exception:
        return None


# ---------------------------------------------------------------
# Failed-login throttle (in memory, per process)
# ---------------------------------------------------------------

_FAILS: dict[str, list[float]] = {}
_WINDOW_SECONDS = 300
_MAX_FAILS = 5


def _recent(key: str, window: int = _WINDOW_SECONDS) -> list[float]:
    cutoff = time.time() - window
    recent = [t for t in _FAILS.get(key, []) if t > cutoff]
    _FAILS[key] = recent
    return recent


def too_many_attempts(
    key: str, limit: int = _MAX_FAILS, window: int = _WINDOW_SECONDS
) -> bool:
    return len(_recent(key, window)) >= limit


def record_failure(key: str, window: int = _WINDOW_SECONDS) -> None:
    _recent(key, window).append(time.time())


def clear_failures(key: str) -> None:
    _FAILS.pop(key, None)
