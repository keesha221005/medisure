import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.consent import require_consent  # noqa: E402
from app.db import Base, LabResult, User, get_session  # noqa: E402
from app.main import app  # noqa: E402

# Tests use a throwaway in-memory database, so they never touch your real data.
engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)


def override_session():
    with Session(engine) as session:
        yield session


@pytest.fixture
def client():
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[require_consent] = lambda: User(id=1, role="customer")
    yield TestClient(app)
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)


def payload(**changes):
    result = {"test": "hdl", "value": 45, "unit": "mg/dL", "source": "report"}
    return {"test_date": "2026-01-15", "results": [result | changes]}


def test_saves_confirmed_values(client):
    response = client.post("/confirmations", json=payload())
    assert response.status_code == 201
    with Session(engine) as session:
        assert session.scalars(select(LabResult)).one().value == 45


@pytest.mark.parametrize("changes", [{"value": -1}, {"unit": "%"}, {"test": "xyz"}])
def test_rejects_bad_values(client, changes):
    assert client.post("/confirmations", json=payload(**changes)).status_code == 422
