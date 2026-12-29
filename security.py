import hashlib
import hmac
import secrets

from fastapi import Header, HTTPException
from sqlalchemy import text

ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """Never store the password itself: store a random salt + PBKDF2 hash of the password."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS).hex()
    return hmac.compare_digest(check, digest)  # constant-time comparison


def new_token() -> str:
    return secrets.token_hex(32)  # 64 random hex characters


def get_current_user(authorization: str = Header(default="")) -> dict:
    """FastAPI dependency: reads 'Authorization: Bearer <token>' and returns the logged-in user.

    Used in every protected endpoint as:  user: dict = Depends(get_current_user)
    """
    from database import engine  # imported here to avoid a circular import

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not logged in")
    token = authorization.removeprefix("Bearer ")
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT u.id, u.username FROM sessions s "
                 "JOIN users u ON u.id = s.user_id WHERE s.token = :token"),
            {"token": token},
        ).mappings().first()
    if row is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return dict(row)
