from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from dj_library.adapters.outbound.persistence.migrate import ensure_schema
from dj_library.bootstrap.settings import Settings


def create_database_engine(database_url: str) -> Engine:
    if database_url.startswith("sqlite:///./"):
        db_path = Path(database_url.removeprefix("sqlite:///"))
        db_path.parent.mkdir(parents=True, exist_ok=True)
    if database_url.endswith(":memory:") or ":memory:" in database_url:
        return create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return create_engine(
        database_url,
        connect_args={"check_same_thread": False} if database_url.startswith("sqlite") else {},
        pool_pre_ping=True,
    )


def create_session_factory(engine: Engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def create_schema(engine: Engine, settings: Settings | None = None) -> int:
    settings = settings or Settings()
    return ensure_schema(engine, settings.database_url, settings.default_workspace_name)
