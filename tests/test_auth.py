def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_demo_account_can_log_in(client):
    response = client.post("/api/auth/login", json={"username": "demo", "password": "demo1234"})
    assert response.status_code == 200
    assert response.json()["username"] == "demo"
    assert len(response.json()["token"]) == 64


def test_register_login_me_logout(client):
    credentials = {"username": "artem_test", "password": "secret123"}
    assert client.post("/api/auth/register", json=credentials).status_code == 201

    token = client.post("/api/auth/login", json=credentials).json()["token"]
    headers = {"Authorization": "Bearer " + token}
    assert client.get("/api/auth/me", headers=headers).json()["username"] == "artem_test"

    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/auth/me", headers=headers).status_code == 401  # token no longer valid


def test_duplicate_username(client):
    credentials = {"username": "same_name", "password": "secret123"}
    assert client.post("/api/auth/register", json=credentials).status_code == 201
    assert client.post("/api/auth/register", json=credentials).status_code == 409


def test_wrong_password(client):
    response = client.post("/api/auth/login", json={"username": "demo", "password": "wrong-pass"})
    assert response.status_code == 401


def test_register_validation(client):
    assert client.post("/api/auth/register", json={"username": "ab", "password": "secret123"}).status_code == 422
    assert client.post("/api/auth/register", json={"username": "bad name!", "password": "secret123"}).status_code == 422
    assert client.post("/api/auth/register", json={"username": "okname", "password": "123"}).status_code == 422


def test_endpoints_require_login(client):
    assert client.get("/api/projects").status_code == 401
    assert client.get("/api/tasks").status_code == 401
    assert client.get("/api/tasks", headers={"Authorization": "Bearer fake"}).status_code == 401


def test_password_is_not_stored_in_plain_text():
    from sqlalchemy import text
    from database import engine

    with engine.connect() as conn:
        stored = conn.execute(text("SELECT password_hash FROM users WHERE username = 'demo'")).scalar()
    assert "demo1234" not in stored
    assert "$" in stored  # salt$hash
