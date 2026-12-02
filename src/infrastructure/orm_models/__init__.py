"""Importerer alle ORM-modeller, så de er registreret på Base.metadata (bruges af Alembic)."""

from infrastructure.orm_models.booking_orm import BookingModel
from infrastructure.orm_models.event_orm import EventModel
from infrastructure.orm_models.refresh_token_orm import RefreshTokenModel
from infrastructure.orm_models.user_orm import UserModel
from infrastructure.orm_models.venue_orm import VenueModel

__all__ = ["BookingModel", "EventModel", "RefreshTokenModel", "UserModel", "VenueModel"]
