import os
import tempfile
import uuid

# Fresh temporary SQLite database for every test run (or an empty PostgreSQL database
# given in TEST_DATABASE_URL). Must be set BEFORE main is imported,
# because database.py reads it on import.
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or (
    "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db"))

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture(scope="session")
def client():
    return TestClient(app)


@pytest.fixture
def auth(client):
    """Register a new unique user and return the Authorization header for that user."""
    username = "user_" + uuid.uuid4().hex[:8]
    response = client.post("/api/auth/register", json={"username": username, "password": "secret123"})
    assert response.status_code == 201
    return {"Authorization": "Bearer " + response.json()["token"]}


@pytest.fixture
def project(client, auth):
    """Create a project for the user from the `auth` fixture."""
    response = client.post("/api/projects", json={"name": "Test project"}, headers=auth)
    assert response.status_code == 201
    return response.json()
