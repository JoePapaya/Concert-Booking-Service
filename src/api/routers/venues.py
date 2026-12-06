from fastapi import APIRouter, Depends, status

from api.data.schema import VenueCreateRequest, VenueResponse
from api.dependencies import Pagination, get_uow, require_roles
from application.unit_of_work import UnitOfWork
from application.use_cases.venue import (
    CreateVenueUseCase,
    DeleteVenueUseCase,
    GetVenueUseCase,
    ListVenuesUseCase,
    UpdateVenueUseCase,
)
from domain.entities.user import User
from domain.enums import UserRole

router = APIRouter(prefix="/venues", tags=["venues"])


@router.get("", response_model=list[VenueResponse])
def list_venues(page: Pagination = Depends(), uow: UnitOfWork = Depends(get_uow)):
    venues = ListVenuesUseCase(uow).execute(page.limit, page.offset)
    return [VenueResponse.from_domain(v) for v in venues]


@router.get("/{venue_id}", response_model=VenueResponse)
def get_venue(venue_id: int, uow: UnitOfWork = Depends(get_uow)):
    return VenueResponse.from_domain(GetVenueUseCase(uow).execute(venue_id))


@router.post("", response_model=VenueResponse, status_code=status.HTTP_201_CREATED)
def create_venue(
    data: VenueCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(require_roles(UserRole.ORGANIZER, UserRole.ADMIN)),
):
    venue = CreateVenueUseCase(uow).execute(actor, data.name, data.address, data.capacity)
    return VenueResponse.from_domain(venue)


@router.put("/{venue_id}", response_model=VenueResponse)
def update_venue(
    venue_id: int,
    data: VenueCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(require_roles(UserRole.ADMIN)),
):
    venue = UpdateVenueUseCase(uow).execute(actor, venue_id, data.name, data.address, data.capacity)
    return VenueResponse.from_domain(venue)


@router.delete("/{venue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_venue(
    venue_id: int,
    uow: UnitOfWork = Depends(get_uow),
    actor: User = Depends(require_roles(UserRole.ADMIN)),
):
    DeleteVenueUseCase(uow).execute(actor, venue_id)
