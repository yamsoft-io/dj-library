"""Add analysis_failed counter to import jobs."""

from alembic import op
import sqlalchemy as sa


revision = "003_import_analysis_failed"
down_revision = "002_saas_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "import_jobs",
        sa.Column("analysis_failed", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("import_jobs", "analysis_failed")
