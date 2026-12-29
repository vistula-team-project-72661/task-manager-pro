def test_stats_for_new_user_are_empty(client, auth):
    stats = client.get("/api/stats", headers=auth).json()
    assert stats["total"] == 0
    assert stats["done_percent"] == 0
    assert stats["projects"] == []


def test_stats_counts(client, auth, project):
    pid = project["id"]
    empty = client.post("/api/projects", json={"name": "Empty project"}, headers=auth).json()

    tasks = [
        {"title": "A", "status": "done", "priority": "high"},
        {"title": "B", "status": "done", "priority": "low"},
        {"title": "C", "status": "todo", "priority": "high", "due_date": "2020-01-01"},       # overdue
        {"title": "D", "status": "in_progress", "priority": "medium", "due_date": "2099-01-01"},
        {"title": "E", "status": "done", "priority": "medium", "due_date": "2020-01-01"},     # done -> not overdue
    ]
    for task in tasks:
        assert client.post("/api/tasks", json={"project_id": pid, **task}, headers=auth).status_code == 201

    stats = client.get("/api/stats", headers=auth).json()
    assert stats["total"] == 5
    assert stats["by_status"] == {"todo": 1, "in_progress": 1, "done": 3}
    assert stats["by_priority"] == {"low": 1, "medium": 2, "high": 2}
    assert stats["overdue"] == 1
    assert stats["done_percent"] == 60

    by_name = {p["name"]: p for p in stats["projects"]}
    assert by_name["Test project"] == {"id": pid, "name": "Test project", "total": 5, "done": 3, "percent": 60}
    assert by_name["Empty project"]["total"] == 0          # LEFT JOIN keeps empty projects
    assert by_name["Empty project"]["id"] == empty["id"]


def test_stats_require_login(client):
    assert client.get("/api/stats").status_code == 401
