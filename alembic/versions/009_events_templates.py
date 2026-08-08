"""Events and set templates."""

from alembic import op
import sqlalchemy as sa

revision = "009_events_templates"
down_revision = "008_set_performance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "set_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("name", sa.String(250)),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("genre_constraints", sa.JSON(), server_default="[]"),
        sa.Column("target_track_count", sa.Integer(), nullable=True),
        sa.Column("energy_profile", sa.JSON(), server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("name", sa.String(250)),
        sa.Column("venue", sa.String(250), nullable=True),
        sa.Column("date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("genre_constraints", sa.JSON(), server_default="[]"),
        sa.Column("template_id", sa.Integer(), sa.ForeignKey("set_templates.id"), nullable=True),
        sa.Column("playlist_id", sa.Integer(), sa.ForeignKey("playlists.id"), nullable=True),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    with op.batch_alter_table("set_performances") as batch_op:
        batch_op.create_foreign_key(
            "fk_set_performances_event",
            "events",
            ["event_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("set_performances") as batch_op:
        batch_op.drop_constraint("fk_set_performances_event", type_="foreignkey")
    op.drop_table("events")
    op.drop_table("set_templates")
