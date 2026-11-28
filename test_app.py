import os, tempfile
import database

# Use a throwaway database so tests never touch devtrack.db
database.DB = os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def login(client, email="demo@devtrack.com", password="demo1234"):
    return client.post("/login", data={"email": email, "password": password})


def test_login_page_loads(client):
    assert client.get("/login").status_code == 200


def test_dashboard_requires_login(client):
    r = client.get("/dashboard")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_demo_user_can_log_in(client):
    assert login(client).status_code == 302
    page = client.get("/dashboard")
    assert page.status_code == 200 and b"Total projects" in page.data


def test_wrong_password_is_rejected(client):
    r = login(client, password="wrong-password")
    assert r.status_code == 200 and b"Incorrect email or password" in r.data


def test_register_rejects_short_password(client):
    r = client.post("/register", data={"name": "Test User", "email": "short@test.com",
                                       "password": "abc", "confirm": "abc"})
    assert r.status_code == 200 and b"at least 8 characters" in r.data


def test_register_then_access_dashboard(client):
    r = client.post("/register", data={"name": "New Student", "email": "new@test.com",
                                       "password": "password1", "confirm": "password1"})
    assert r.status_code == 302
    assert client.get("/dashboard").status_code == 200


def test_create_project_and_see_it_listed(client):
    login(client)
    r = client.post("/projects/new", data={"title": "CI Test Project", "deadline": "2027-06-01",
                                           "priority": "High", "status": "Active", "progress": "25"})
    assert r.status_code == 302
    assert b"CI Test Project" in client.get("/projects").data


def test_invalid_github_url_is_rejected(client):
    login(client)
    r = client.post("/projects/new", data={"title": "Bad Repo", "deadline": "2027-06-01",
                                           "priority": "Low", "status": "Planning", "progress": "0",
                                           "repo_url": "not-a-url"})
    assert r.status_code == 200 and b"Repository must look like" in r.data


def test_completing_a_project_sets_progress_to_100(client):
    login(client)
    r = client.post("/projects/1/status", data={"status": "Completed"})
    assert r.status_code == 302
    assert b"100% complete" in client.get("/projects/1").data
