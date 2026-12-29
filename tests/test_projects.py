def test_project_crud(client, auth):
    created = client.post("/api/projects", json={"name": "Thesis", "description": "Diploma"}, headers=auth)
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert created.json()["task_count"] == 0

    assert client.get(f"/api/projects/{project_id}", headers=auth).json()["name"] == "Thesis"

    updated = client.put(f"/api/projects/{project_id}", json={"name": "Thesis 2027"}, headers=auth)
    assert updated.status_code == 200
    assert updated.json()["name"] == "Thesis 2027"

    names = [p["name"] for p in client.get("/api/projects", headers=auth).json()]
    assert "Thesis 2027" in names

    assert client.delete(f"/api/projects/{project_id}", headers=auth).status_code == 204
    assert client.get(f"/api/projects/{project_id}", headers=auth).status_code == 404


def test_project_validation(client, auth):
    assert client.post("/api/projects", json={"name": ""}, headers=auth).status_code == 422
    assert client.post("/api/projects", json={"name": "x" * 101}, headers=auth).status_code == 422


def test_deleting_project_deletes_its_tasks(client, auth, project):
    task = client.post("/api/tasks", json={"project_id": project["id"], "title": "Will be removed"},
                       headers=auth).json()
    client.delete(f"/api/projects/{project['id']}", headers=auth)
    assert client.get(f"/api/tasks/{task['id']}", headers=auth).status_code == 404


def test_users_cannot_see_each_others_projects(client, auth, project):
    other = client.post("/api/auth/register", json={"username": "other_user", "password": "secret123"}).json()
    other_headers = {"Authorization": "Bearer " + other["token"]}

    assert client.get(f"/api/projects/{project['id']}", headers=other_headers).status_code == 404
    assert client.delete(f"/api/projects/{project['id']}", headers=other_headers).status_code == 404
    assert client.get("/api/projects", headers=other_headers).json() == []
