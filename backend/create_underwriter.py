"""Create an underwriter account. Run: python backend/create_underwriter.py"""
from getpass import getpass
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.auth import RegisterIn, create_user
from app.db import get_engine

data = RegisterIn(email=input("Email: "), password=getpass("Password (10+ characters): "))
with Session(get_engine()) as session:
    try:
        create_user(session, data.email, data.password, "underwriter")
    except HTTPException as error:
        raise SystemExit(error.detail)
print("Underwriter account created.")