
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import text

from database import engine, now_iso
from schemas import Credentials
from security import get_current_user, hash_password, new_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def create_session(conn, user_id: int) -> str:
    token = new_token()
    conn.execute(
        text("INSERT INTO sessions (token, user_id, created_at) VALUES (:t, :u, :c)"),
        {"t": token, "u": user_id, "c": now_iso()},
    )
    return token


@router.post("/register", status_code=201)
def register(data: Credentials):
    with engine.begin() as conn:
        exists = conn.execute(
            text("SELECT id FROM users WHERE LOWER(username) = LOWER(:u)"), {"u": data.username}
        ).first()
        if exists:
            raise HTTPException(status_code=409, detail="Username already taken")
        user_id = conn.execute(
            text("INSERT INTO users (username, password_hash, created_at) "
                 "VALUES (:u, :p, :c) RETURNING id"),
            {"u": data.username, "p": hash_password(data.password), "c": now_iso()},
        ).scalar()
        token = create_session(conn, user_id)
    return {"token": token, "username": data.username}


@router.post("/login")
def login(data: Credentials):
    with engine.begin() as conn:
        user = conn.execute(
            text("SELECT id, username, password_hash FROM users WHERE LOWER(username) = LOWER(:u)"),
            {"u": data.username},
        ).mappings().first()
        # Same message for "no such user" and "wrong password" - don't reveal which usernames exist
        if user is None or not verify_password(data.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Wrong username or password")
        token = create_session(conn, user["id"])
    return {"token": token, "username": user["username"]}


@router.post("/logout", status_code=204)
def logout(authorization: str = Header(default=""), user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM sessions WHERE token = :t"),
                     {"t": authorization.removeprefix("Bearer ")})


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user
