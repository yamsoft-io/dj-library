"""Allow the same track URI in multiple sources (multi-tenant workspace imports)."""

from alembic import op
import sqlalchemy as sa

revision = "005_track_location_per_source"
down_revision = "004_subscription_tier"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    indexes = {idx["name"] for idx in inspector.get_indexes("track_locations")}
    if "ix_track_locations_uri" in indexes:
        with op.batch_alter_table("track_locations") as batch_op:
            batch_op.drop_index("ix_track_locations_uri")
    uniques = {uc["name"] for uc in inspector.get_unique_constraints("track_locations")}
    if "uq_track_locations_source_uri" not in uniques:
        with op.batch_alter_table("track_locations") as batch_op:
            batch_op.create_unique_constraint(
                "uq_track_locations_source_uri",
                ["source_id", "uri"],
            )
    with op.batch_alter_table("track_locations") as batch_op:
        batch_op.create_index("ix_track_locations_uri", ["uri"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("track_locations") as batch_op:
        batch_op.drop_index("ix_track_locations_uri")
        batch_op.drop_constraint("uq_track_locations_source_uri", type_="unique")
        batch_op.create_index("ix_track_locations_uri", ["uri"], unique=True)
