"""Persisted dig crates and playlist crate link."""

from alembic import op
import sqlalchemy as sa

revision = "010_crates"
down_revision = "009_events_templates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "crates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("name", sa.String(250), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("genre", sa.String(64), nullable=True),
        sa.Column("bpm_min", sa.Float(), nullable=True),
        sa.Column("bpm_max", sa.Float(), nullable=True),
        sa.Column("energy_focus", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "crate_tracks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("crate_id", sa.Integer(), sa.ForeignKey("crates.id"), index=True),
        sa.Column("track_id", sa.Integer(), sa.ForeignKey("tracks.id"), index=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("crate_id", "track_id"),
    )
    with op.batch_alter_table("playlists") as batch_op:
        batch_op.add_column(sa.Column("crate_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_playlists_crate_id",
            "crates",
            ["crate_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("playlists") as batch_op:
        batch_op.drop_constraint("fk_playlists_crate_id", type_="foreignkey")
        batch_op.drop_column("crate_id")
    op.drop_table("crate_tracks")
    op.drop_table("crates")
