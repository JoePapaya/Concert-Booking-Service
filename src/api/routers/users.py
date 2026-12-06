from fastapi import APIRouter, Depends

from api.data.schema import RoleUpdateRequest, UserResponse
from api.dependencies import Pagination, get_current_user, get_uow, require_roles
from application.unit_of_work import UnitOfWork
from application.user_use_cases import ChangeUserRoleUseCase, ListUsersUseCase
from domain.entities.user import User
from domain.enums import UserRole

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserResponse)
def read_me(current_user: User = Depends(get_current_user)):
    return UserResponse.from_domain(current_user)


@router.get("", response_model=list[UserResponse])
def list_users(
    page: Pagination = Depends(),
    uow: UnitOfWork = Depends(get_uow),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    users = ListUsersUseCase(uow).execute(admin, page.limit, page.offset)
    return [UserResponse.from_domain(u) for u in users]


@router.patch("/{user_id}/role", response_model=UserResponse)
def change_role(
    user_id: int,
    data: RoleUpdateRequest,
    uow: UnitOfWork = Depends(get_uow),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
):
    """Kun admin: forfrem en bruger til fx `organizer`."""
    user = ChangeUserRoleUseCase(uow).execute(admin, user_id, data.role)
    return UserResponse.from_domain(user)
