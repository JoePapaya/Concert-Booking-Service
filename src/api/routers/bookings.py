from fastapi import APIRouter, Depends, status

from api.container import Container
from api.data.schema import BookingCreateRequest, BookingResponse, BookingUpdateRequest
from api.dependencies import Pagination, get_container, get_current_user, get_uow
from application.unit_of_work import UnitOfWork
from application.use_cases.booking import (
    CancelBookingUseCase,
    ChangeBookingQuantityUseCase,
    CreateBookingUseCase,
    GetBookingUseCase,
    ListBookingsUseCase,
)
from domain.entities.user import User

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    data: BookingCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
    actor: User = Depends(get_current_user),
):
    """Book billetter. Prisen beregnes af den konfigurerede prisstrategi."""
    booking = CreateBookingUseCase(uow, container.booking_factory).execute(
        actor, data.event_id, data.quantity, data.user_id
    )
    return BookingResponse.from_domain(booking)


@router.get("", response_model=list[BookingResponse])
def list_bookings(
    page: Pagination = Depends(),
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(get_current_user),
):
    """Egne bookinger (admin ser alle)."""
    bookings = ListBookingsUseCase(uow).execute(actor, page.limit, page.offset)
    return [BookingResponse.from_domain(b) for b in bookings]


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: int,
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(get_current_user),
):
    return BookingResponse.from_domain(GetBookingUseCase(uow).execute(actor, booking_id))


@router.patch("/{booking_id}", response_model=BookingResponse)
def change_quantity(
    booking_id: int,
    data: BookingUpdateRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
    actor: User = Depends(get_current_user),
):
    booking = ChangeBookingQuantityUseCase(uow, container.clock).execute(
        actor, booking_id, data.quantity
    )
    return BookingResponse.from_domain(booking)


@router.delete("/{booking_id}", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
    actor: User = Depends(get_current_user),
):
    """Annullerer bookingen (soft delete) og frigiver billetterne igen."""
    booking = CancelBookingUseCase(uow, container.clock).execute(actor, booking_id)
    return BookingResponse.from_domain(booking)
