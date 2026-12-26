from sqlalchemy import select
from sqlalchemy.orm import Session
from test_auth import PASSWORD, REPORT, client, engine, login, register  # noqa: F401

from app.auth import create_user
from app.db import AuditEvent


def events():
    with Session(engine) as session:
        return list(session.scalars(select(AuditEvent).order_by(AuditEvent.id)))


def test_actions_are_recorded_without_values(client):  # noqa: F811
    register(client, "a@example.com")
    headers = login(client, "a@example.com")
    client.post("/confirmations", json=REPORT, headers=headers)
    client.get("/reports", headers=headers)
    client.delete("/consent", headers=headers)
    assert [e.action for e in events()] == [
        "account_created", "login", "consent_given", "report_saved", "reports_viewed", "consent_withdrawn",
    ]
    text = " ".join(e.detail or "" for e in events())
    assert "45" not in text and PASSWORD not in text


def test_failed_login_is_recorded(client):  # noqa: F811
    register(client, "a@example.com")
    client.post("/auth/login", data={"username": "a@example.com", "password": "wrong-password"})
    assert events()[-1].action == "login_failed"


def test_only_underwriters_read_the_log(client):  # noqa: F811
    register(client, "a@example.com")
    assert client.get("/audit", headers=login(client, "a@example.com")).status_code == 403
    with Session(engine) as session:
        create_user(session, "u@example.com", PASSWORD, "underwriter")
    assert client.get("/audit", headers=login(client, "u@example.com")).status_code == 200
