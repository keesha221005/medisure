"""Registration, login and role checks."""
import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import Argon2Error
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record
from app.db import User, get_session

TOKEN_MINUTES = 30
router = APIRouter(prefix="/auth")
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash("not-a-real-password")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def secret_key():
    key = os.environ.get("SECRET_KEY", "")
    if len(key) < 32:
        raise RuntimeError("Set SECRET_KEY to a random string of at least 32 characters.")
    return key


class RegisterIn(BaseModel):
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=10, max_length=128)


def create_user(session, email, password, role):
    user = User(email=email.strip().lower(), password_hash=hasher.hash(password), role=role)
    session.add(user)
    try:
        session.flush()  # assigns user.id
        record(session, "account_created", user.id, f"role={role}")
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "That email is already registered.")
    return user


@router.post("/register", status_code=201)
def register(data: RegisterIn, session: Session = Depends(get_session)):
    # The role is fixed here: nobody can sign themselves up as an underwriter.
    create_user(session, data.email, data.password, "customer")
    return {"message": "Account created."}


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = session.scalar(select(User).where(User.email == form.username.strip().lower()))
    known_id = user.id if user else None
    try:
        # Check a dummy hash for unknown emails so both cases take similar time.
        hasher.verify(user.password_hash if user else DUMMY_HASH, form.password)
    except Argon2Error:
        user = None
    if not user:
        record(session, "login_failed", known_id)
        session.commit()
        raise HTTPException(401, "Wrong email or password.")
    record(session, "login", user.id)
    session.commit()
    expires = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, secret_key(), algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "role": user.role}


def current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    error = HTTPException(401, "Please log in again.", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, secret_key(), algorithms=["HS256"], options={"require": ["exp", "sub"]})
        user = session.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, ValueError):
        raise error
    if not user:
        raise error
    return user
