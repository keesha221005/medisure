import sys
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.consent import require_consent  # noqa: E402
from app.main import MAX_BYTES, app  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def logged_in():
    app.dependency_overrides[require_consent] = lambda: None
    yield
    app.dependency_overrides.clear()


def upload(content):
    return client.post("/reports", files={"file": ("x.pdf", content, "application/pdf")})


def make_pdf(text=None):
    with pymupdf.open() as doc:
        page = doc.new_page()
        if text:
            page.insert_text((50, 100), text)
        return doc.tobytes()


def test_valid_report():
    response = upload(make_pdf("HbA1c: 5.4 % (Ref: 4.0 - 5.6)"))
    assert response.status_code == 200
    assert response.json()["results"]["hba1c"]["value"] == 5.4


def test_rejects_non_pdf():
    assert upload(b"hello").status_code == 415


def test_rejects_large_file():
    assert upload(b"%PDF-" + b"0" * MAX_BYTES).status_code == 413


def test_rejects_damaged_pdf():
    assert upload(b"%PDF-1.7 broken").status_code == 422


def test_rejects_pdf_without_text():
    assert upload(make_pdf()).status_code == 422
