"""Pydantic-schemas (DTO'er) for request/response.

Schemas er API'ets kontrakt og holdes adskilt fra domæne-entiteterne, så domænet kan
ændres uden at bryde klienter (og omvendt). Requests bruger `extra="forbid"`, så
ukendte felter (fx `"role": "admin"` ved oprettelse) afvises med 422 i stedet for at
blive ignoreret - beskytter mod "mass assignment".
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from domain.booking import MAX_TICKETS_PER_BOOKING, Booking
from domain.enums import BookingStatus, UserRole
from domain.event import Event
from domain.user import User
from domain.venue import Venue


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Name = Annotated[str, Field(min_length=1, max_length=200)]


# --- Venues -----------------------------------------------------------------------
class VenueCreateRequest(RequestModel):
    name: Name = Field(..., examples=["Royal Arena"])
    address: str = Field(..., min_length=1, max_length=300, examples=["Hannemanns Allé 18"])
    capacity: int = Field(..., ge=1, le=1_000_000, examples=[15000])


class VenueResponse(BaseModel):
    id: int
    name: str
    address: str
    capacity: int

    @classmethod
    def from_domain(cls, venue: Venue) -> VenueResponse:
        return cls(id=venue.id, name=venue.name, address=venue.address, capacity=venue.capacity)


# --- Events -----------------------------------------------------------------------
class EventCreateRequest(RequestModel):
    title: Name = Field(..., examples=["Rockkoncert 2027"])
    description: str = Field("", max_length=5000, examples=["Årets store sommerkoncert"])
    venue_id: int = Field(..., ge=1, examples=[1])
    start_time: datetime = Field(..., examples=["2027-08-15T20:00:00Z"])
    end_time: datetime = Field(..., examples=["2027-08-15T23:00:00Z"])
    ticket_price: Decimal = Field(
        ..., ge=0, le=100_000, max_digits=8, decimal_places=2, examples=[299.95]
    )
    capacity: int | None = Field(
        None, ge=1, le=1_000_000, description="Udelades = venues kapacitet", examples=[5000]
    )


class EventResponse(BaseModel):
    id: int
    title: str
    description: str
    venue_id: int
    organizer_id: int | None
    start_time: datetime
    end_time: datetime
    ticket_price: float
    currency: str
    capacity: int
    tickets_sold: int
    available_tickets: int

    @classmethod
    def from_domain(cls, event: Event) -> EventResponse:
        return cls(
            id=event.id,
            title=event.title,
            description=event.description,
            venue_id=event.venue_id,
            organizer_id=event.organizer_id,
            start_time=event.start_time,
            end_time=event.end_time,
            ticket_price=float(event.ticket_price.amount),
            currency=event.ticket_price.currency,
            capacity=event.capacity,
            tickets_sold=event.tickets_sold,
            available_tickets=event.available_tickets,
        )


# --- Bookings ---------------------------------------------------------------------
class BookingCreateRequest(RequestModel):
    event_id: int = Field(..., ge=1, examples=[1])
    quantity: int = Field(1, ge=1, le=MAX_TICKETS_PER_BOOKING, examples=[2])
    user_id: int | None = Field(
        None, ge=1, description="Kun admin: opret booking på vegne af en anden bruger"
    )


class BookingUpdateRequest(RequestModel):
    quantity: int = Field(..., ge=1, le=MAX_TICKETS_PER_BOOKING, examples=[3])


class BookingResponse(BaseModel):
    id: int
    booking_number: str
    event_id: int
    user_id: int
    quantity: int
    unit_price: float
    total_price: float
    booking_date: datetime
    status: BookingStatus

    @classmethod
    def from_domain(cls, booking: Booking) -> BookingResponse:
        return cls(
            id=booking.id,
            booking_number=booking.booking_number,
            event_id=booking.assigned_event,
            user_id=booking.assigned_user,
            quantity=booking.quantity,
            unit_price=float(booking.unit_price),
            total_price=float(booking.total_price),
            booking_date=booking.booking_date,
            status=booking.status,
        )


# --- Users & auth -----------------------------------------------------------------
class UserCreateRequest(RequestModel):
    name: Name = Field(..., examples=["Anders Fog"])
    email: EmailStr = Field(..., examples=["anders@example.com"])
    password: str = Field(..., min_length=8, max_length=72, examples=["Sikker-kode-123"])

    @field_validator("password")
    @classmethod
    def password_policy(cls, value: str) -> str:
        # bcrypt bruger kun de første 72 *bytes* (æøå fylder 2 bytes i UTF-8).
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Adgangskoden må højst fylde 72 bytes")
        if value.isdigit() or value.isalpha():
            raise ValueError("Adgangskoden skal indeholde både bogstaver og tal/tegn")
        return value


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole

    @classmethod
    def from_domain(cls, user: User) -> UserResponse:
        return cls(id=user.id, name=user.name, email=user.email, role=user.role)


class RoleUpdateRequest(RequestModel):
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105  (OAuth2 token-type, ikke et password)
    expires_in: int


class RefreshRequest(RequestModel):
    refresh_token: str = Field(..., min_length=10, max_length=4096)


class ErrorResponse(BaseModel):
    detail: str
    error: str
