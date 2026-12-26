from test_auth import REPORT, PASSWORD, client, engine, register  # noqa: F401
from sqlalchemy.orm import Session

from app.auth import create_user


def headers_for(client, email):
    response = client.post("/auth/login", data={"username": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def give(client, headers):
    version = client.get("/consent", headers=headers).json()["version"]
    return client.post("/consent", json={"version": version}, headers=headers)


def test_cannot_save_without_consent(client):  # noqa: F811
    register(client, "a@example.com")
    headers = headers_for(client, "a@example.com")
    assert client.post("/confirmations", json=REPORT, headers=headers).status_code == 403
    assert give(client, headers).status_code == 201
    assert client.post("/confirmations", json=REPORT, headers=headers).status_code == 201


def test_old_notice_version_is_rejected(client):  # noqa: F811
    register(client, "a@example.com")
    headers = headers_for(client, "a@example.com")
    assert client.post("/consent", json={"version": "old"}, headers=headers).status_code == 409


def test_withdrawal_stops_processing(client):  # noqa: F811
    register(client, "a@example.com")
    customer = headers_for(client, "a@example.com")
    give(client, customer)
    client.post("/confirmations", json=REPORT, headers=customer)
    with Session(engine) as session:
        create_user(session, "u@example.com", PASSWORD, "underwriter")
    underwriter = headers_for(client, "u@example.com")
    assert len(client.get("/reports", headers=underwriter).json()) == 1

    client.delete("/consent", headers=customer)
    assert client.post("/confirmations", json=REPORT, headers=customer).status_code == 403
    assert client.get("/reports", headers=underwriter).json() == []
    assert len(client.get("/reports", headers=customer).json()) == 1
