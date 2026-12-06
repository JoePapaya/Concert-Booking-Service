"""FastAPI-dependencies: binder HTTP-laget til containeren og use cases."""

from collections.abc import Callable

from fastapi import Depends, Query, Request
from fastapi.security import OAuth2PasswordBearer

from api.container import Container
from application.authorization import require_role
from application.unit_of_work import UnitOfWork
from application.use_cases.auth import AuthenticateUseCase
from domain.entities.user import User
from domain.enums import UserRole

# tokenUrl peger på login-endpointet, så "Authorize"-knappen i Swagger UI virker.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_uow(container: Container = Depends(get_container)) -> UnitOfWork:
    return container.uow_factory()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
) -> User:
    return AuthenticateUseCase(uow, container.token_service).execute(token)


def require_roles(*roles: UserRole) -> Callable[..., User]:
    """Grovkornet rolle-tjek på endpoint-niveau. Finkornede regler (ejerskab) ligger
    i use cases."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        require_role(current_user, *roles)
        return current_user

    return dependency


class Pagination:
    def __init__(
        self,
        limit: int = Query(50, ge=1, le=100, description="Maks antal resultater"),
        offset: int = Query(0, ge=0, le=100_000, description="Antal resultater der springes over"),
    ):
        self.limit = limit
        self.offset = offset
