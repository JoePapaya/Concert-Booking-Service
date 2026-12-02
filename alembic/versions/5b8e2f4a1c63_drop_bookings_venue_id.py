"""Fjern bookings.venue_id (single source of truth)

Revision ID: 5b8e2f4a1c63
Revises: 3c1d2a9b7f10
Create Date: 2026-12-02 12:00:00

En booking hører til et event, og eventet kender sit venue. Den kopierede
venue_id på bookingen kunne komme ud af trit med eventet, hvis eventet blev
flyttet til et andet venue. Venue'et findes nu altid via events.venue_id.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "5b8e2f4a1c63"
down_revision: str | Sequence[str] | None = "3c1d2a9b7f10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # PostgreSQL fjerner automatisk fremmednøglen sammen med kolonnen.
    op.drop_column("bookings", "venue_id")


def downgrade() -> None:
    op.add_column("bookings", sa.Column("venue_id", sa.Integer(), nullable=True))
    op.execute(
        "UPDATE bookings SET venue_id = events.venue_id FROM events WHERE bookings.event_id = events.id"
    )
    op.alter_column("bookings", "venue_id", nullable=False)
    op.create_foreign_key(
        "bookings_venue_id_fkey", "bookings", "venues", ["venue_id"], ["id"], ondelete="RESTRICT"
    )
