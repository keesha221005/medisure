"""Tell Alembic which database to use and what the tables should look like."""
import os

from alembic import context
from sqlalchemy import create_engine

from app.db import Base

url = os.environ.get("DATABASE_URL")
if not url:
    raise RuntimeError("Set the DATABASE_URL environment variable.")

with create_engine(url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
