import os
from datetime import datetime, timezone

from sqlalchemy import Column, ForeignKey, Integer, MetaData, String, Table, create_engine, text

from security import hash_password

# Without DATABASE_URL we use a local SQLite file, so the app runs without installing a database.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./local.db")

# Neon gives "postgresql://..." - tell SQLAlchemy to use the psycopg driver
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData()

# ---------- Tables ----------
users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(30), nullable=False, unique=True),
    Column("password_hash", String(200), nullable=False),
    Column("created_at", String(40), nullable=False),
)

# One row = one logged-in session (the token is sent by the browser in every request)
sessions = Table(
    "sessions", metadata,
    Column("token", String(64), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("created_at", String(40), nullable=False),
)

projects = Table(
    "projects", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("name", String(100), nullable=False),
    Column("description", String(500), nullable=False),
    Column("created_at", String(40), nullable=False),
)

tasks = Table(
    "tasks", metadata,
    Column("id", Integer, primary_key=True),
    Column("project_id", Integer, ForeignKey("projects.id"), nullable=False),
    Column("title", String(200), nullable=False),
    Column("description", String(1000), nullable=False),
    Column("status", String(20), nullable=False),      # todo / in_progress / done
    Column("priority", String(10), nullable=False),    # low / medium / high
    Column("due_date", String(10), nullable=True),     # YYYY-MM-DD or NULL
    Column("created_at", String(40), nullable=False),
)


def now_iso() -> str:
    """Current UTC time as text, e.g. 2026-12-26T10:00:00+00:00"""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    """Create tables if they don't exist and add a demo account to an empty database."""
    metadata.create_all(engine)
    with engine.begin() as conn:
        if conn.execute(text("SELECT COUNT(*) FROM users")).scalar() > 0:
            return
        now = "2026-12-26T10:00:00+00:00"
        user_id = conn.execute(
            text("INSERT INTO users (username, password_hash, created_at) "
                 "VALUES (:u, :p, :c) RETURNING id"),
            {"u": "demo", "p": hash_password("demo1234"), "c": now},
        ).scalar()
        uni = conn.execute(
            text("INSERT INTO projects (user_id, name, description, created_at) "
                 "VALUES (:uid, :n, :d, :c) RETURNING id"),
            {"uid": user_id, "n": "University", "d": "Vistula courses", "c": now},
        ).scalar()
        home = conn.execute(
            text("INSERT INTO projects (user_id, name, description, created_at) "
                 "VALUES (:uid, :n, :d, :c) RETURNING id"),
            {"uid": user_id, "n": "Home", "d": "Things to do at home", "c": now},
        ).scalar()
        demo_tasks = [
            (uni, "Prepare semester project defence", "high", "in_progress", "2027-01-10"),
            (uni, "Submit Cross-App REST assignment", "high", "done", "2026-12-27"),
            (uni, "Read about SQL JOIN", "medium", "todo", "2026-12-20"),
            (home, "Buy groceries", "low", "todo", None),
            (home, "Clean the room", "medium", "done", None),
        ]
        conn.execute(
            text("INSERT INTO tasks (project_id, title, description, status, priority, due_date, created_at) "
                 "VALUES (:pid, :t, '', :s, :p, :d, :c)"),
            [{"pid": pid, "t": t, "p": p, "s": s, "d": d, "c": now} for pid, t, p, s, d in demo_tasks],
        )
