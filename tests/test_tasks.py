def make_task(client, auth, project_id, **fields):
    body = {"project_id": project_id, "title": "Task", **fields}
    response = client.post("/api/tasks", json=body, headers=auth)
    assert response.status_code == 201, response.text
    return response.json()


def test_task_crud(client, auth, project):
    task = make_task(client, auth, project["id"], title="Write README", priority="high", due_date="2027-01-02")
    assert task["status"] == "todo"           # default value
    assert task["project_name"] == "Test project"

    changed = {"project_id": project["id"], "title": "Write README.md", "priority": "low",
               "status": "in_progress", "due_date": None}
    updated = client.put(f"/api/tasks/{task['id']}", json=changed, headers=auth)
    assert updated.status_code == 200
    assert updated.json()["title"] == "Write README.md"
    assert updated.json()["due_date"] is None

    assert client.delete(f"/api/tasks/{task['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/tasks/{task['id']}", headers=auth).status_code == 404


def test_change_status(client, auth, project):
    task = make_task(client, auth, project["id"])
    response = client.patch(f"/api/tasks/{task['id']}/status", json={"status": "done"}, headers=auth)
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_task_validation(client, auth, project):
    pid = project["id"]
    bad_bodies = [
        {"project_id": pid, "title": ""},                           # empty title
        {"project_id": pid, "title": "x", "priority": "urgent"},    # not allowed priority
        {"project_id": pid, "title": "x", "status": "finished"},    # not allowed status
        {"project_id": pid, "title": "x", "due_date": "31-12-2026"},  # wrong date format
        {"title": "no project"},                                    # missing project_id
    ]
    for body in bad_bodies:
        assert client.post("/api/tasks", json=body, headers=auth).status_code == 422, body


def test_task_in_foreign_or_missing_project(client, auth):
    assert client.post("/api/tasks", json={"project_id": 999999, "title": "x"}, headers=auth).status_code == 404


def test_filters_and_search(client, auth, project):
    pid = project["id"]
    make_task(client, auth, pid, title="Buy milk", priority="low")
    make_task(client, auth, pid, title="Fix bug in API", priority="high", status="in_progress")
    make_task(client, auth, pid, title="Fix typo", priority="high", status="done")

    def titles(**params):
        response = client.get("/api/tasks", params={"project_id": pid, **params}, headers=auth)
        assert response.status_code == 200
        return [t["title"] for t in response.json()]

    assert sorted(titles(priority="high")) == ["Fix bug in API", "Fix typo"]
    assert titles(status="done") == ["Fix typo"]
    assert sorted(titles(search="fix")) == ["Fix bug in API", "Fix typo"]
    assert titles(search="FIX", status="in_progress") == ["Fix bug in API"]
    assert titles(sort="title") == ["Buy milk", "Fix bug in API", "Fix typo"]
    assert titles(sort="priority")[-1] == "Buy milk"          # low priority goes last


def test_sort_by_deadline_puts_empty_dates_last(client, auth, project):
    pid = project["id"]
    make_task(client, auth, pid, title="No deadline")
    make_task(client, auth, pid, title="Later", due_date="2027-05-01")
    make_task(client, auth, pid, title="Sooner", due_date="2027-01-01")
    response = client.get("/api/tasks", params={"project_id": pid, "sort": "due_date"}, headers=auth)
    assert [t["title"] for t in response.json()] == ["Sooner", "Later", "No deadline"]


def test_invalid_sort_is_rejected(client, auth):
    response = client.get("/api/tasks", params={"sort": "id; DROP TABLE tasks"}, headers=auth)
    assert response.status_code == 422


def test_users_cannot_touch_each_others_tasks(client, auth, project):
    task = make_task(client, auth, project["id"], title="Private")
    other = client.post("/api/auth/register", json={"username": "intruder", "password": "secret123"}).json()
    other_headers = {"Authorization": "Bearer " + other["token"]}

    assert client.get(f"/api/tasks/{task['id']}", headers=other_headers).status_code == 404
    assert client.patch(f"/api/tasks/{task['id']}/status", json={"status": "done"},
                        headers=other_headers).status_code == 404
    assert client.delete(f"/api/tasks/{task['id']}", headers=other_headers).status_code == 404
    assert client.get("/api/tasks", headers=other_headers).json() == []
