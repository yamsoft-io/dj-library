"""Per-user track metadata and backfill workspace memberships."""

from alembic import op
import sqlalchemy as sa

revision = "007_per_user_metadata"
down_revision = "006_saas_product_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()

    # Backfill workspace_members for users without membership rows.
    conn.execute(
        sa.text(
            """
            INSERT INTO workspace_members (workspace_id, user_id, role, joined_at)
            SELECT u.workspace_id, u.id, 'admin', u.created_at
            FROM users u
            WHERE NOT EXISTS (
                SELECT 1 FROM workspace_members wm
                WHERE wm.workspace_id = u.workspace_id AND wm.user_id = u.id
            )
            """
        )
    )

    op.create_table(
        "user_metadata_v2",
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("track_id", sa.Integer(), sa.ForeignKey("tracks.id"), primary_key=True),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("energy_override", sa.Float(), nullable=True),
        sa.Column("bpm_override", sa.Float(), nullable=True),
        sa.Column("key_override", sa.String(40), nullable=True),
        sa.Column("tags", sa.JSON(), server_default="[]"),
        sa.Column("notes", sa.Text(), nullable=True),
    )

    # Copy existing metadata to each workspace member (shared notes become per-member copies).
    conn.execute(
        sa.text(
            """
            INSERT INTO user_metadata_v2 (
                workspace_id, user_id, track_id, rating, energy_override,
                bpm_override, key_override, tags, notes
            )
            SELECT um.workspace_id, wm.user_id, um.track_id, um.rating,
                   um.energy_override, um.bpm_override, um.key_override,
                   um.tags, um.notes
            FROM user_metadata um
            JOIN workspace_members wm ON wm.workspace_id = um.workspace_id
            """
        )
    )

    op.drop_table("user_metadata")
    op.rename_table("user_metadata_v2", "user_metadata")


def downgrade() -> None:
    conn = op.get_bind()

    op.create_table(
        "user_metadata_v1",
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), primary_key=True),
        sa.Column("track_id", sa.Integer(), sa.ForeignKey("tracks.id"), primary_key=True),
        sa.Column("rating", sa.Integer(), nullable=True),
        sa.Column("energy_override", sa.Float(), nullable=True),
        sa.Column("bpm_override", sa.Float(), nullable=True),
        sa.Column("key_override", sa.String(40), nullable=True),
        sa.Column("tags", sa.JSON(), server_default="[]"),
        sa.Column("notes", sa.Text(), nullable=True),
    )

    conn.execute(
        sa.text(
            """
            INSERT INTO user_metadata_v1 (
                workspace_id, track_id, rating, energy_override,
                bpm_override, key_override, tags, notes
            )
            SELECT um.workspace_id, um.track_id, um.rating, um.energy_override,
                   um.bpm_override, um.key_override, um.tags, um.notes
            FROM user_metadata um
            JOIN (
                SELECT workspace_id, MIN(user_id) AS user_id
                FROM user_metadata
                GROUP BY workspace_id, track_id
            ) pick ON pick.workspace_id = um.workspace_id
                AND pick.user_id = um.user_id
                AND um.track_id = um.track_id
            """
        )
    )

    op.drop_table("user_metadata")
    op.rename_table("user_metadata_v1", "user_metadata")
