"""Users, events, bookings og refresh tokens

Revision ID: 3c1d2a9b7f10
Revises: e9f508cdcb94
Create Date: 2026-11-26 12:00:00

Opretter resten af skemaet oven på venues-tabellen. Bemærk de constraints der
håndhæver forretningsregler i databasen (defense in depth):
  * ck_events_tickets_sold:          0 <= tickets_sold <= capacity  (intet oversalg)
  * uq_bookings_active_user_event:   højst én aktiv booking pr. (bruger, event)
  * ix_events_venue_start:           indeks til interval-overlap-tjekket
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "3c1d2a9b7f10"
down_revision: str | Sequence[str] | None = "e9f508cdcb94"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint("ck_venues_capacity_positive", "venues", "capacity > 0")

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("customer", "organizer", "admin", name="user_role", native_enum=False,
                    length=20, create_constraint=True),
            nullable=False,
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "venue_id", sa.Integer(), sa.ForeignKey("venues.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "organizer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ticket_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("tickets_sold", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("end_time > start_time", name="ck_events_time_range"),
        sa.CheckConstraint("capacity > 0", name="ck_events_capacity_positive"),
        sa.CheckConstraint(
            "tickets_sold >= 0 AND tickets_sold <= capacity", name="ck_events_tickets_sold"
        ),
        sa.CheckConstraint("ticket_price >= 0", name="ck_events_price_non_negative"),
    )
    op.create_index("ix_events_venue_start", "events", ["venue_id", "start_time"])
    op.create_index("ix_events_organizer_id", "events", ["organizer_id"])

    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("booking_number", sa.String(20), nullable=False, unique=True),
        sa.Column(
            "event_id", sa.Integer(), sa.ForeignKey("events.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "venue_id", sa.Integer(), sa.ForeignKey("venues.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("booking_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            sa.Enum("confirmed", "cancelled", name="booking_status", native_enum=False,
                    length=20, create_constraint=True),
            nullable=False,
        ),
        sa.CheckConstraint("quantity BETWEEN 1 AND 10", name="ck_bookings_quantity"),
    )
    op.create_index("ix_bookings_event_id", "bookings", ["event_id"])
    op.create_index("ix_bookings_user_id", "bookings", ["user_id"])
    op.create_index(
        "uq_bookings_active_user_event",
        "bookings",
        ["user_id", "event_id"],
        unique=True,
        postgresql_where=sa.text("status = 'confirmed'"),
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("jti", sa.String(64), nullable=False, unique=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])


def downgrade() -> None:
    op.drop_table("refresh_tokens")
    op.drop_table("bookings")
    op.drop_table("events")
    op.drop_table("users")
    op.drop_constraint("ck_venues_capacity_positive", "venues", type_="check")
