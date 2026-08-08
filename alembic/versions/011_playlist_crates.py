"""Playlist-to-crate many-to-many for multi-crate sets."""

from alembic import op
import sqlalchemy as sa

revision = "011_playlist_crates"
down_revision = "010_crates"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "playlist_crates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("playlist_id", sa.Integer(), sa.ForeignKey("playlists.id"), index=True),
        sa.Column("crate_id", sa.Integer(), sa.ForeignKey("crates.id"), index=True),
        sa.UniqueConstraint("playlist_id", "crate_id"),
    )
    op.execute(
        """
        INSERT INTO playlist_crates (playlist_id, crate_id)
        SELECT id, crate_id FROM playlists WHERE crate_id IS NOT NULL
        """
    )


def downgrade() -> None:
    op.drop_table("playlist_crates")
