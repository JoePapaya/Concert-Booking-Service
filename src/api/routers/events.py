from datetime import datetime

from fastapi import APIRouter, Depends, Query, status

from api.container import Container
from api.data.schema import EventCreateRequest, EventResponse
from api.dependencies import Pagination, get_container, get_uow, require_roles
from application.event_use_cases import (
    CreateEventUseCase,
    DeleteEventUseCase,
    EventData,
    GetEventUseCase,
    ListEventsUseCase,
    UpdateEventUseCase,
)
from application.unit_of_work import UnitOfWork
from domain.entities.user import User
from domain.enums import UserRole

router = APIRouter(prefix="/events", tags=["events"])

_managers = require_roles(UserRole.ORGANIZER, UserRole.ADMIN)


def _to_data(data: EventCreateRequest) -> EventData:
    return EventData(**data.model_dump())


@router.get("", response_model=list[EventResponse])
def list_events(
    page: Pagination = Depends(),
    venue_id: int | None = Query(None, ge=1),
    starts_after: datetime | None = Query(None, description="Kun events der starter efter"),
    uow: UnitOfWork = Depends(get_uow),
):
    events = ListEventsUseCase(uow).execute(page.limit, page.offset, venue_id, starts_after)
    return [EventResponse.from_domain(e) for e in events]


@router.get("/{event_id}", response_model=EventResponse)
def get_event(event_id: int, uow: UnitOfWork = Depends(get_uow)):
    return EventResponse.from_domain(GetEventUseCase(uow).execute(event_id))


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    data: EventCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
    actor: User = Depends(_managers),
):
    """Opret event. Afvises med 409 hvis venue'et allerede er booket i tidsrummet."""
    event = CreateEventUseCase(uow, container.clock).execute(actor, _to_data(data))
    return EventResponse.from_domain(event)


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    data: EventCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
    actor: User = Depends(_managers),
):
    event = UpdateEventUseCase(uow, container.clock).execute(actor, event_id, _to_data(data))
    return EventResponse.from_domain(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(_managers),
):
    DeleteEventUseCase(uow).execute(actor, event_id)
