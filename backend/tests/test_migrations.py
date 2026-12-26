from pathlib import Path

from alembic import command
from alembic.config import Config

CONFIG = Path(__file__).resolve().parents[1] / "alembic.ini"


def test_migrations_match_the_models(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    config = Config(str(CONFIG))
    command.upgrade(config, "head")
    command.check(config)  # fails if a model changed without a migration
    command.downgrade(config, "base")
