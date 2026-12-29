from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import text

from database import engine
from security import get_current_user

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("")
def get_stats(user: dict = Depends(get_current_user)):
    uid = {"uid": user["id"]}
    with engine.connect() as conn:
        # 1. How many tasks have each status (GROUP BY)
        by_status = conn.execute(text(
            "SELECT t.status, COUNT(*) AS count FROM tasks t "
            "JOIN projects p ON p.id = t.project_id "
            "WHERE p.user_id = :uid GROUP BY t.status"), uid).mappings().all()

        # 2. How many tasks have each priority
        by_priority = conn.execute(text(
            "SELECT t.priority, COUNT(*) AS count FROM tasks t "
            "JOIN projects p ON p.id = t.project_id "
            "WHERE p.user_id = :uid GROUP BY t.priority"), uid).mappings().all()

        # 3. Overdue = deadline is in the past and the task is not done
        overdue = conn.execute(text(
            "SELECT COUNT(*) FROM tasks t JOIN projects p ON p.id = t.project_id "
            "WHERE p.user_id = :uid AND t.due_date IS NOT NULL "
            "AND t.due_date < :today AND t.status <> 'done'"),
            {**uid, "today": date.today().isoformat()}).scalar()

        # 4. Progress of each project (LEFT JOIN keeps projects without tasks)
        per_project = conn.execute(text(
            "SELECT p.id, p.name, COUNT(t.id) AS total, "
            "SUM(CASE WHEN t.status = 'done' THEN 1 ELSE 0 END) AS done "
            "FROM projects p LEFT JOIN tasks t ON t.project_id = p.id "
            "WHERE p.user_id = :uid GROUP BY p.id, p.name ORDER BY p.id"), uid).mappings().all()

    status_counts = {"todo": 0, "in_progress": 0, "done": 0}
    status_counts.update({r["status"]: r["count"] for r in by_status})
    priority_counts = {"low": 0, "medium": 0, "high": 0}
    priority_counts.update({r["priority"]: r["count"] for r in by_priority})
    total = sum(status_counts.values())

    return {
        "total": total,
        "by_status": status_counts,
        "by_priority": priority_counts,
        "overdue": overdue,
        "done_percent": round(100 * status_counts["done"] / total) if total else 0,
        "projects": [
            {
                "id": r["id"],
                "name": r["name"],
                "total": r["total"],
                "done": r["done"] or 0,
                "percent": round(100 * (r["done"] or 0) / r["total"]) if r["total"] else 0,
            }
            for r in per_project
        ],
    }
