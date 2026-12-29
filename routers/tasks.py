from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from database import engine, now_iso
from routers.projects import find_project
from schemas import Priority, Status, StatusIn, TaskIn
from security import get_current_user

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

# JOIN with projects so that a user can only ever see tasks from their own projects
SELECT_TASK = (
    "SELECT t.id, t.project_id, p.name AS project_name, t.title, t.description, "
    "t.status, t.priority, t.due_date, t.created_at "
    "FROM tasks t JOIN projects p ON p.id = t.project_id "
)

# Sorting options. The ORDER BY text comes only from this dictionary,
# never directly from the user - this protects against SQL injection.
SORT_OPTIONS = {
    "created": "t.id DESC",
    "due_date": "CASE WHEN t.due_date IS NULL THEN 1 ELSE 0 END, t.due_date, t.id",
    "priority": "CASE t.priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, t.id",
    "title": "LOWER(t.title), t.id",
}


def find_task(conn, task_id: int, user_id: int) -> dict:
    row = conn.execute(
        text(SELECT_TASK + "WHERE t.id = :id AND p.user_id = :uid"),
        {"id": task_id, "uid": user_id},
    ).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return dict(row)


def task_params(data: TaskIn) -> dict:
    params = data.model_dump()
    params["due_date"] = data.due_date.isoformat() if data.due_date else None
    return params


@router.get("")
def list_tasks(
    project_id: int | None = None,
    status: Status | None = None,
    priority: Priority | None = None,
    search: str | None = None,
    sort: Literal["created", "due_date", "priority", "title"] = "created",
    user: dict = Depends(get_current_user),
):
    sql = SELECT_TASK + "WHERE p.user_id = :uid"
    params = {"uid": user["id"]}
    if project_id is not None:
        sql += " AND t.project_id = :project_id"
        params["project_id"] = project_id
    if status:
        sql += " AND t.status = :status"
        params["status"] = status
    if priority:
        sql += " AND t.priority = :priority"
        params["priority"] = priority
    if search:
        sql += " AND LOWER(t.title) LIKE :search"
        params["search"] = "%" + search.lower() + "%"
    sql += " ORDER BY " + SORT_OPTIONS[sort]

    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


@router.get("/{task_id}")
def get_task(task_id: int, user: dict = Depends(get_current_user)):
    with engine.connect() as conn:
        return find_task(conn, task_id, user["id"])


@router.post("", status_code=201)
def create_task(data: TaskIn, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_project(conn, data.project_id, user["id"])  # project must be ours
        new_id = conn.execute(
            text("INSERT INTO tasks (project_id, title, description, status, priority, due_date, created_at) "
                 "VALUES (:project_id, :title, :description, :status, :priority, :due_date, :created_at) "
                 "RETURNING id"),
            {**task_params(data), "created_at": now_iso()},
        ).scalar()
        return find_task(conn, new_id, user["id"])


@router.put("/{task_id}")
def update_task(task_id: int, data: TaskIn, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_task(conn, task_id, user["id"])
        find_project(conn, data.project_id, user["id"])  # can move only to our own project
        conn.execute(
            text("UPDATE tasks SET project_id = :project_id, title = :title, description = :description, "
                 "status = :status, priority = :priority, due_date = :due_date WHERE id = :id"),
            {**task_params(data), "id": task_id},
        )
        return find_task(conn, task_id, user["id"])


@router.patch("/{task_id}/status")
def change_status(task_id: int, data: StatusIn, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_task(conn, task_id, user["id"])
        conn.execute(text("UPDATE tasks SET status = :s WHERE id = :id"), {"s": data.status, "id": task_id})
        return find_task(conn, task_id, user["id"])


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_task(conn, task_id, user["id"])
        conn.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})
