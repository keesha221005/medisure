# MediSure AI

A web app that reads lab values from medical report PDFs, lets the user verify them, and saves them securely to their account. It is the first stage of an explainable insurance underwriting support system.

> All reports in this project are synthetic. It does not give medical advice or real insurance quotes.

![Confirmation screen](docs/confirm-screen.png)

## Features

- Extracts values from text PDFs, and uses OCR for scanned PDFs
- Requires the user to check every OCR value before saving
- Lets the user correct or manually add values
- Login with customer and underwriter roles
- Customers see only their own reports; underwriters can list all reports through the API

**Supported tests:** hemoglobin, total cholesterol, HDL, LDL, fasting glucose, HbA1c, creatinine, ALT

## Workflow

Register or log in → upload report → text extraction or OCR → verify values → save

## Tech stack

Python, FastAPI, SQLAlchemy, PostgreSQL, PyMuPDF, Tesseract OCR, React, Vite, pytest

## Setup (Windows PowerShell)

You need Python 3.12, Node.js, PostgreSQL and Tesseract OCR. Create an empty database named `medisure`.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

$env:DATABASE_URL = "postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/medisure"
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
uvicorn app.main:app --app-dir backend --reload
alembic -c backend\alembic.ini upgrade head
```

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API documentation is at http://127.0.0.1:8000/docs.

To create an underwriter account (needs `DATABASE_URL` set):

```powershell
python backend\create_underwriter.py
```

## Testing and accuracy

```powershell
python -m pytest backend\tests -q
python backend\evaluate.py
python backend\evaluate.py scanned
```

A result counts as correct only if value, unit and reference range all match.

| Test set (20 synthetic reports, 3 layouts) | Correct results |
|---|---|
| Text PDFs | 100% |
| Simulated scans | 100% |

The extraction rules were tuned on these same reports, so real-world accuracy is expected to be lower.

## Known limitations

- Not tested on real laboratory reports
- OCR can misread numbers, so values must be verified
- No login rate limiting or password reset
- No consent record or audit log yet

## Planned

Consent and audit log, risk model, explainable predictions, indicative premium simulation, underwriter dashboard.