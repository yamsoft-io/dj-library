"""SaaS product features: profiles, teams, notifications, auth tokens."""

from alembic import op
import sqlalchemy as sa

revision = "006_saas_product_features"
down_revision = "005_track_location_per_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("email_verified", sa.Boolean(), server_default="false"))
        batch_op.add_column(sa.Column("verification_token", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("reset_token", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("reset_token_expires", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("oauth_provider", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("oauth_id", sa.String(255), nullable=True))
        batch_op.add_column(sa.Column("public_slug", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("bio", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("genres", sa.JSON(), server_default="[]"))
        batch_op.add_column(sa.Column("featured_playlist_ids", sa.JSON(), server_default="[]"))
        batch_op.create_index("ix_users_public_slug", ["public_slug"], unique=True)

    op.create_table(
        "workspace_members",
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("role", sa.String(20), server_default="editor"),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "workspace_invites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("email", sa.String(320), index=True),
        sa.Column("role", sa.String(20), server_default="editor"),
        sa.Column("token", sa.String(64), unique=True, index=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("workspace_id", sa.Integer(), sa.ForeignKey("workspaces.id"), index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True, index=True),
        sa.Column("kind", sa.String(50), index=True),
        sa.Column("title", sa.String(250)),
        sa.Column("body", sa.Text(), nullable=True),
        sa.Column("read", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("workspace_invites")
    op.drop_table("workspace_members")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_public_slug")
        batch_op.drop_column("featured_playlist_ids")
        batch_op.drop_column("genres")
        batch_op.drop_column("bio")
        batch_op.drop_column("public_slug")
        batch_op.drop_column("oauth_id")
        batch_op.drop_column("oauth_provider")
        batch_op.drop_column("reset_token_expires")
        batch_op.drop_column("reset_token")
        batch_op.drop_column("verification_token")
        batch_op.drop_column("email_verified")
