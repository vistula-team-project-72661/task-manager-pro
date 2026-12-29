
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from database import engine, now_iso
from schemas import ProjectIn
from security import get_current_user

router = APIRouter(prefix="/api/projects", tags=["projects"])

SELECT_PROJECT = (
    "SELECT p.id, p.name, p.description, p.created_at, "
    "COUNT(t.id) AS task_count "
    "FROM projects p LEFT JOIN tasks t ON t.project_id = p.id "
)


def find_project(conn, project_id: int, user_id: int) -> dict:
    """Return the project only if it belongs to the logged-in user, otherwise 404."""
    row = conn.execute(
        text(SELECT_PROJECT + "WHERE p.id = :id AND p.user_id = :uid GROUP BY p.id, p.name, p.description, p.created_at"),
        {"id": project_id, "uid": user_id},
    ).mappings().first()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return dict(row)


@router.get("")
def list_projects(user: dict = Depends(get_current_user)):
    with engine.connect() as conn:
        rows = conn.execute(
            text(SELECT_PROJECT + "WHERE p.user_id = :uid "
                 "GROUP BY p.id, p.name, p.description, p.created_at ORDER BY p.id"),
            {"uid": user["id"]},
        ).mappings().all()
    return [dict(r) for r in rows]


@router.get("/{project_id}")
def get_project(project_id: int, user: dict = Depends(get_current_user)):
    with engine.connect() as conn:
        return find_project(conn, project_id, user["id"])


@router.post("", status_code=201)
def create_project(data: ProjectIn, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        new_id = conn.execute(
            text("INSERT INTO projects (user_id, name, description, created_at) "
                 "VALUES (:uid, :name, :description, :created_at) RETURNING id"),
            {**data.model_dump(), "uid": user["id"],
             "created_at": now_iso()},
        ).scalar()
        return find_project(conn, new_id, user["id"])


@router.put("/{project_id}")
def update_project(project_id: int, data: ProjectIn, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_project(conn, project_id, user["id"])
        conn.execute(
            text("UPDATE projects SET name = :name, description = :description WHERE id = :id"),
            {**data.model_dump(), "id": project_id},
        )
        return find_project(conn, project_id, user["id"])


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: int, user: dict = Depends(get_current_user)):
    with engine.begin() as conn:
        find_project(conn, project_id, user["id"])
        # first the tasks of the project, then the project itself (one transaction)
        conn.execute(text("DELETE FROM tasks WHERE project_id = :id"), {"id": project_id})
        conn.execute(text("DELETE FROM projects WHERE id = :id"), {"id": project_id})
