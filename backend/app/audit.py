"""Audit log: who did what, and when. Never put medical values or passwords here."""
from app.db import AuditEvent


def record(session, action, user_id=None, detail=None):
    """Add an event. The caller commits, so it is saved together with the action."""
    session.add(AuditEvent(action=action, user_id=user_id, detail=detail))
