from __future__ import annotations

from sqlalchemy import Engine, inspect, text

from alembic import command
from alembic.config import Config

from dj_library.domain.entities import Workspace, utc_now

from .repositories import SqlAlchemyWorkspaceRepository


def _table_exists(engine: Engine, table: str) -> bool:
    return table in inspect(engine).get_table_names()


def _column_exists(engine: Engine, table: str, column: str) -> bool:
    if not _table_exists(engine, table):
        return False
    return any(col["name"] == column for col in inspect(engine).get_columns(table))


def _current_alembic_revision(engine: Engine) -> str | None:
    if not _table_exists(engine, "alembic_version"):
        return None
    with engine.connect() as connection:
        row = connection.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).fetchone()
        return row[0] if row else None


def detect_legacy_stamp_revision(engine: Engine) -> str | None:
    """Stamp pre-Alembic or partially-migrated databases before running upgrade."""
    if _current_alembic_revision(engine) is not None:
        return None
    if not _table_exists(engine, "tracks"):
        return None
    if _column_exists(engine, "library_sources", "workspace_id"):
        return "002_saas_features"
    return "001_baseline"


def bootstrap_alembic_revision(database_url: str, engine: Engine) -> None:
    stamp_revision = detect_legacy_stamp_revision(engine)
    if stamp_revision is None:
        return
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    command.stamp(config, stamp_revision)


def run_migrations(database_url: str, engine: Engine | None = None) -> None:
    if engine is not None:
        bootstrap_alembic_revision(database_url, engine)
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", database_url)
    if engine is not None:
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            connection.commit()
            config.attributes.pop("connection", None)
    else:
        from .database import create_database_engine

        bootstrap_alembic_revision(database_url, create_database_engine(database_url))
        command.upgrade(config, "head")


def seed_default_workspace(engine: Engine, name: str = "Default") -> int:
    from sqlalchemy.orm import Session

    with Session(engine) as session:
        repo = SqlAlchemyWorkspaceRepository(session)
        existing = repo.get_default()
        if existing:
            return existing.id or 1
        workspace = Workspace(name=name, created_at=utc_now())
        repo.add(workspace)
        session.commit()
        return workspace.id or 1


def ensure_schema(engine: Engine, database_url: str, default_workspace_name: str) -> int:
    run_migrations(database_url, engine=engine)
    return seed_default_workspace(engine, default_workspace_name)
