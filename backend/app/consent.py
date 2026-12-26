"""Consent: show the notice, record agreement, allow withdrawal."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.audit import record
from app.auth import current_user
from app.db import Consent, User, get_session

# Change the version whenever the wording changes, so users are asked again.
VERSION = "2026-12-v1"
NOTICE = [
    "What we collect: the lab report you upload, the test date and the values you confirm.",
    "Why: to extract, check and store your health values in this demo application.",
    "Who can see saved values: you and authorised underwriters. The uploaded file itself is not stored by the application.",
    "You can withdraw at any time using the button on the main screen. Uploading and saving then stop, and underwriters no longer see your reports. Saved reports are not deleted automatically.",
    "Questions or complaints: privacy@example.com. You may also complain to the Data Protection Board of India.",
    "This is a portfolio demonstration. Do not upload real medical reports.",
]

router = APIRouter(prefix="/consent")


def active_consent(session, user_id):
    return session.scalar(
        select(Consent).where(
            Consent.user_id == user_id,
            Consent.version == VERSION,
            Consent.withdrawn_at.is_(None),
        )
    )


def require_consent(user: User = Depends(current_user), session: Session = Depends(get_session)):
    if not active_consent(session, user.id):
        raise HTTPException(403, "Please give consent before using this feature.")
    return user


class ConsentIn(BaseModel):
    version: str


@router.get("")
def get_consent(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return {"version": VERSION, "notice": NOTICE, "given": bool(active_consent(session, user.id))}


@router.post("", status_code=201)
def give_consent(data: ConsentIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    if data.version != VERSION:
        raise HTTPException(409, "The notice has changed. Reload and read it again.")
    if not active_consent(session, user.id):
        session.add(Consent(user_id=user.id, version=VERSION))
        record(session, "consent_given", user.id, f"version={VERSION}")
        session.commit()
    return {"given": True}


@router.delete("")
def withdraw_consent(user: User = Depends(current_user), session: Session = Depends(get_session)):
    # Keep the rows: they are the proof of what was agreed and when.
    session.execute(
        update(Consent)
        .where(Consent.user_id == user.id, Consent.withdrawn_at.is_(None))
        .values(withdrawn_at=datetime.now(timezone.utc))
    )
    record(session, "consent_withdrawn", user.id)
    session.commit()
    return {"given": False}
