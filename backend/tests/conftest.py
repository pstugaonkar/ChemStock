import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://chemstock:chemstock@127.0.0.1:5432/chemstock",
)

from app.core.config import settings  # noqa: E402
from app.main import create_app  # noqa: E402


def _admin_url(url: str) -> str:
    if url.rsplit("/", 1)[-1].startswith("chemstock"):
        return url.rsplit("/", 1)[0] + "/postgres"
    return url


@pytest.fixture(scope="session")
def test_database_url() -> str:
    base = os.environ.get("DATABASE_URL", settings.database_url)
    admin = create_engine(_admin_url(base), isolation_level="AUTOCOMMIT", poolclass=NullPool)
    with admin.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = 'chemstock_test'")
        ).scalar()
        if not exists:
            connection.execute(text("CREATE DATABASE chemstock_test"))
    admin.dispose()
    return base.rsplit("/", 1)[0] + "/chemstock_test"


@pytest.fixture(scope="session")
def migrated(test_database_url: str):
    os.environ["DATABASE_URL"] = test_database_url
    settings.database_url = test_database_url
    from alembic import command
    from alembic.config import Config

    config = Config("alembic.ini")
    command.upgrade(config, "head")
    yield test_database_url


@pytest.fixture()
def db(migrated: str) -> Generator[Session, None, None]:
    engine = create_engine(migrated, poolclass=NullPool)
    SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = SessionFactory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        with engine.begin() as connection:
            connection.execute(
                text(
                    """
                    TRUNCATE TABLE
                      audit_logs,
                      refresh_tokens,
                      project_members,
                      projects,
                      user_roles,
                      organization_memberships,
                      users,
                      laboratories,
                      organizations
                    RESTART IDENTITY CASCADE
                    """
                )
            )
        engine.dispose()


@pytest.fixture()
def client(db: Session, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    from app.api import deps
    from app.core import database

    def override_get_db():
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise

    application = create_app()
    application.dependency_overrides[deps.get_db] = override_get_db
    application.dependency_overrides[database.get_db] = override_get_db
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    with TestClient(application) as test_client:
        yield test_client

