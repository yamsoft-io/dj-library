"""SaaS features: workspaces, playlists, sharing, external metadata."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

revision: str = "002_saas_features"
down_revision: Union[str, None] = "001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    return name in inspect(op.get_bind()).get_table_names()


def _column_exists(table: str, column: str) -> bool:
    bind = op.get_bind()
    if table not in inspect(bind).get_table_names():
        return False
    return any(col["name"] == column for col in inspect(bind).get_columns(table))


def upgrade() -> None:
    if not _table_exists("workspaces"):
        op.create_table(
            "workspaces",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=250), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )

    if not _table_exists("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("email", sa.String(length=320), nullable=False),
            sa.Column("password_hash", sa.String(length=128), nullable=False),
            sa.Column("workspace_id", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("email"),
        )
        op.create_index("ix_users_email", "users", ["email"])
        op.create_index("ix_users_workspace_id", "users", ["workspace_id"])

    bind = op.get_bind()
    workspace_count = bind.execute(sa.text("SELECT COUNT(*) FROM workspaces")).scalar_one()
    if workspace_count == 0:
        op.execute(
            sa.text(
                "INSERT INTO workspaces (id, name, created_at) "
                "VALUES (1, 'Default', CURRENT_TIMESTAMP)"
            )
        )

    if not _table_exists("playlists"):
        op.create_table(
            "playlists",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("workspace_id", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=250), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("share_token", sa.String(length=64), nullable=True),
            sa.Column("is_public", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("share_token"),
        )
        op.create_index("ix_playlists_workspace_id", "playlists", ["workspace_id"])
        op.create_index("ix_playlists_share_token", "playlists", ["share_token"])

    if not _table_exists("playlist_tracks"):
        op.create_table(
            "playlist_tracks",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("playlist_id", sa.Integer(), nullable=False),
            sa.Column("track_id", sa.Integer(), nullable=False),
            sa.Column("position", sa.Integer(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.ForeignKeyConstraint(["playlist_id"], ["playlists.id"]),
            sa.ForeignKeyConstraint(["track_id"], ["tracks.id"]),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("playlist_id", "track_id"),
        )
        op.create_index("ix_playlist_tracks_playlist_id", "playlist_tracks", ["playlist_id"])
        op.create_index("ix_playlist_tracks_track_id", "playlist_tracks", ["track_id"])

    if not _column_exists("library_sources", "workspace_id"):
        with op.batch_alter_table("library_sources") as batch:
            batch.add_column(sa.Column("workspace_id", sa.Integer(), server_default="1", nullable=False))
            batch.create_foreign_key("fk_library_sources_workspace_id", "workspaces", ["workspace_id"], ["id"])
            batch.create_index("ix_library_sources_workspace_id", ["workspace_id"])

    if not _column_exists("import_jobs", "workspace_id"):
        with op.batch_alter_table("import_jobs") as batch:
            batch.add_column(sa.Column("workspace_id", sa.Integer(), server_default="1", nullable=False))
            batch.create_foreign_key("fk_import_jobs_workspace_id", "workspaces", ["workspace_id"], ["id"])
            batch.create_index("ix_import_jobs_workspace_id", ["workspace_id"])

    if not _column_exists("track_locations", "external_metadata"):
        with op.batch_alter_table("track_locations") as batch:
            batch.add_column(
                sa.Column("external_metadata", sa.JSON(), server_default="{}", nullable=False)
            )

    # Migrate user_metadata to workspace-scoped composite key when still on legacy PK.
    if _column_exists("user_metadata", "track_id") and not _column_exists("user_metadata", "workspace_id"):
        op.execute(
            """
            CREATE TABLE user_metadata_new (
                workspace_id INTEGER NOT NULL DEFAULT 1,
                track_id INTEGER NOT NULL,
                rating INTEGER,
                energy_override FLOAT,
                bpm_override FLOAT,
                key_override VARCHAR(40),
                tags JSON NOT NULL,
                notes TEXT,
                PRIMARY KEY (workspace_id, track_id),
                FOREIGN KEY(workspace_id) REFERENCES workspaces (id),
                FOREIGN KEY(track_id) REFERENCES tracks (id)
            )
            """
        )
        op.execute(
            """
            INSERT INTO user_metadata_new (
                workspace_id, track_id, rating, energy_override, bpm_override,
                key_override, tags, notes
            )
            SELECT 1, track_id, rating, energy_override, bpm_override, key_override, tags, notes
            FROM user_metadata
            """
        )
        op.drop_table("user_metadata")
        op.execute("ALTER TABLE user_metadata_new RENAME TO user_metadata")


def downgrade() -> None:
    op.execute(
        """
        CREATE TABLE user_metadata_old (
            track_id INTEGER NOT NULL PRIMARY KEY,
            rating INTEGER,
            energy_override FLOAT,
            bpm_override FLOAT,
            key_override VARCHAR(40),
            tags JSON NOT NULL,
            notes TEXT,
            FOREIGN KEY(track_id) REFERENCES tracks (id)
        )
        """
    )
    op.execute(
        """
        INSERT INTO user_metadata_old (
            track_id, rating, energy_override, bpm_override, key_override, tags, notes
        )
        SELECT track_id, rating, energy_override, bpm_override, key_override, tags, notes
        FROM user_metadata WHERE workspace_id = 1
        """
    )
    op.drop_table("user_metadata")
    op.execute("ALTER TABLE user_metadata_old RENAME TO user_metadata")

    with op.batch_alter_table("track_locations") as batch:
        batch.drop_column("external_metadata")

    with op.batch_alter_table("import_jobs") as batch:
        batch.drop_index("ix_import_jobs_workspace_id")
        batch.drop_constraint("fk_import_jobs_workspace_id", type_="foreignkey")
        batch.drop_column("workspace_id")

    with op.batch_alter_table("library_sources") as batch:
        batch.drop_index("ix_library_sources_workspace_id")
        batch.drop_constraint("fk_library_sources_workspace_id", type_="foreignkey")
        batch.drop_column("workspace_id")

    op.drop_table("playlist_tracks")
    op.drop_table("playlists")
    op.drop_table("users")
    op.drop_table("workspaces")
