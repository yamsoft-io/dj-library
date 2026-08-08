"""Add subscription tier and Stripe fields to workspaces."""

from alembic import op
import sqlalchemy as sa

revision = "004_subscription_tier"
down_revision = "003_import_analysis_failed"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {col["name"] for col in inspector.get_columns("workspaces")}
    if "subscription_tier" not in columns:
        op.add_column(
            "workspaces",
            sa.Column("subscription_tier", sa.String(length=20), server_default="free", nullable=False),
        )
    if "stripe_customer_id" not in columns:
        op.add_column("workspaces", sa.Column("stripe_customer_id", sa.String(length=255), nullable=True))
    if "stripe_subscription_id" not in columns:
        op.add_column("workspaces", sa.Column("stripe_subscription_id", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("workspaces", "stripe_subscription_id")
    op.drop_column("workspaces", "stripe_customer_id")
    op.drop_column("workspaces", "subscription_tier")
