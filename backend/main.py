"""API for uploading lab reports."""
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import LabResult, Report, get_session
from app.extractor import extract, open_pdf
from app.schemas import ConfirmationIn

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20

app = FastAPI(title="MediSure AI")


@app.post("/reports")
def upload_report(file: UploadFile):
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
            has_text = any(page.get_text().strip() for page in doc)
        if not has_text:
            raise HTTPException(422, "No text found. Scanned reports are not supported yet.")
        results = extract(content)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "The PDF is damaged or could not be read.")

    return {"results": results, "status": "needs_confirmation"}


@app.post("/confirmations", status_code=201)
def save_confirmation(data: ConfirmationIn, session: Session = Depends(get_session)):
    report = Report(
        test_date=data.test_date,
        results=[LabResult(**result.model_dump()) for result in data.results],
    )
    session.add(report)
    session.commit()
    return {"id": report.id, "saved": len(data.results)}