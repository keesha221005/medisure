"""API for uploading lab reports."""
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record
from app.auth import current_user, router as auth_router
from app.consent import require_consent, router as consent_router
from app.db import AuditEvent, Consent, LabResult, Report, User, get_session
from app.extractor import extract, open_pdf
from app.schemas import ConfirmationIn

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20

app = FastAPI(title="MediSure AI")
app.include_router(auth_router)
app.include_router(consent_router)


@app.post("/reports")
def upload_report(file: UploadFile, user: User = Depends(require_consent)):
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 5 MB.")
    # Check the file's contents; its name and content type can be faked.
    if not content.startswith(b"%PDF-"):
        raise HTTPException(415, "Only PDF files are accepted.")

    try:
        with open_pdf(content) as doc:
            if doc.needs_pass:
                raise HTTPException(422, "Password-protected PDFs are not supported.")
            if doc.page_count > MAX_PAGES:
                raise HTTPException(422, f"PDF has more than {MAX_PAGES} pages.")
        results = extract(content)
        if not results:
            raise HTTPException(422, "No lab values were found in this report.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "The PDF is damaged or could not be read.")

    return {"results": results, "status": "needs_confirmation"}


@app.post("/confirmations", status_code=201)
def save_confirmation(
    data: ConfirmationIn,
    user: User = Depends(require_consent),
    session: Session = Depends(get_session),
):
    report = Report(
        user_id=user.id,  # taken from the token, never from the request body
        test_date=data.test_date,
        results=[LabResult(**result.model_dump()) for result in data.results],
    )
    session.add(report)
    session.flush()  # assigns report.id
    record(session, "report_saved", user.id, f"report_id={report.id}")
    session.commit()
    return {"id": report.id, "saved": len(data.results)}


@app.get("/reports")
def list_reports(user: User = Depends(current_user), session: Session = Depends(get_session)):
    query = select(Report).order_by(Report.id)
    if user.role != "underwriter":
        query = query.where(Report.user_id == user.id)
    else:
        # Underwriters only see customers whose consent is still active.
        consented = select(Consent.user_id).where(Consent.withdrawn_at.is_(None))
        query = query.where(Report.user_id.in_(consented))
    reports = [{"id": r.id, "test_date": r.test_date} for r in session.scalars(query)]
    record(session, "reports_viewed", user.id, "report_ids=" + ",".join(str(r["id"]) for r in reports))
    session.commit()
    return reports


@app.get("/audit")
def list_audit_events(user: User = Depends(current_user), session: Session = Depends(get_session)):
    if user.role != "underwriter":
        raise HTTPException(403, "Only underwriters can read the audit log.")
    query = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(100)
    return [
        {"at": e.created_at, "user_id": e.user_id, "action": e.action, "detail": e.detail}
        for e in session.scalars(query)
    ]
