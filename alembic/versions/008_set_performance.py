"""Set performances, playlist versioning, display_name."""

from alembic import op
import sqlalchemy as sa

revision = "008_set_performance"
down_revision = "007_per_user_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("display_name", sa.String(120), nullable=True))

    with op.batch_alter_table("playlists") as batch_op:
        batch_op.add_column(sa.Column("parent_playlist_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("version_label", sa.String(120), nullable=True))
        batch_op.add_column(sa.Column("version_number", sa.Integer(), server_default="1"))
        batch_op.create_foreign_key(
            "fk_playlists_parent",
            "playlists",
            ["parent_playlist_id"],
            ["id"],
        )

    op.create_table(
        "set_performances",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("playlist_id", sa.Integer(), sa.ForeignKey("playlists.id"), index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), index=True),
        sa.Column("event_id", sa.Integer(), nullable=True),
        sa.Column("event_name", sa.String(250), nullable=True),
        sa.Column("performed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "set_performance_tracks",
        sa.Column("performance_id", sa.Integer(), sa.ForeignKey("set_performances.id"), primary_key=True),
        sa.Column("track_id", sa.Integer(), sa.ForeignKey("tracks.id"), primary_key=True),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("crowd_response", sa.String(20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("set_performance_tracks")
    op.drop_table("set_performances")
    with op.batch_alter_table("playlists") as batch_op:
        batch_op.drop_constraint("fk_playlists_parent", type_="foreignkey")
        batch_op.drop_column("version_number")
        batch_op.drop_column("version_label")
        batch_op.drop_column("parent_playlist_id")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("display_name")
