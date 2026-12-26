import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth import create_user  # noqa: E402
from app.db import Base, get_session  # noqa: E402
from app.main import app  # noqa: E402

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
PASSWORD = "a-long-test-password"
REPORT = {"test_date": "2026-01-15", "results": [{"test": "hdl", "value": 45, "unit": "mg/dL", "source": "report"}]}


def override_session():
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-only-secret-key-that-is-long-enough")
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_session] = override_session
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def login(client, email, password=PASSWORD):
    response = client.post("/auth/login", data={"username": email, "password": password})
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    version = client.get("/consent", headers=headers).json()["version"]
    client.post("/consent", json={"version": version}, headers=headers)
    return headers


def register(client, email, **extra):
    return client.post("/auth/register", json={"email": email, "password": PASSWORD} | extra)


def test_endpoints_need_login(client):
    assert client.get("/reports").status_code == 401
    assert client.post("/confirmations", json=REPORT).status_code == 401
    assert client.get("/reports", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_wrong_password(client):
    register(client, "a@example.com")
    response = client.post("/auth/login", data={"username": "a@example.com", "password": "wrong-password"})
    assert response.status_code == 401


def test_duplicate_email(client):
    register(client, "a@example.com")
    assert register(client, "A@example.com").status_code == 409


def test_customers_cannot_see_each_other(client):
    register(client, "a@example.com")
    register(client, "b@example.com", role="underwriter")  # the extra field is ignored
    assert client.post("/confirmations", json=REPORT, headers=login(client, "a@example.com")).status_code == 201
    assert client.get("/reports", headers=login(client, "b@example.com")).json() == []


def test_underwriter_sees_all_reports(client):
    register(client, "a@example.com")
    client.post("/confirmations", json=REPORT, headers=login(client, "a@example.com"))
    with Session(engine) as session:
        create_user(session, "u@example.com", PASSWORD, "underwriter")
    assert len(client.get("/reports", headers=login(client, "u@example.com")).json()) == 1
