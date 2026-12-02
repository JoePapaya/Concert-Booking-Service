from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr

from api.container import Container
from api.data.schema import (
    RefreshRequest,
    RequestModel,
    TokenResponse,
    UserCreateRequest,
    UserResponse,
)
from api.dependencies import get_container, get_uow
from application.auth_use_cases import (
    LoginUseCase,
    LogoutUseCase,
    RefreshTokensUseCase,
    TokenPair,
)
from application.unit_of_work import UnitOfWork
from application.user_use_cases import RegisterUserUseCase

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(RequestModel):
    email: EmailStr
    password: str


def _to_response(pair: TokenPair) -> TokenResponse:
    return TokenResponse(
        access_token=pair.access_token,
        refresh_token=pair.refresh_token,
        token_type=pair.token_type,
        expires_in=pair.expires_in,
    )


def _login(request: Request, email: str, password: str, uow: UnitOfWork, c: Container):
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{email.strip().lower()}"
    if not c.login_limiter.hit(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="For mange loginforsøg. Prøv igen senere.",
            headers={"Retry-After": str(c.settings.login_rate_window_seconds)},
        )
    pair = LoginUseCase(uow, c.password_hasher, c.token_service, c.clock).execute(email, password)
    c.login_limiter.reset(key)
    return _to_response(pair)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    data: UserCreateRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
):
    """Opret en ny bruger. Nye brugere får altid rollen `customer`."""
    user = RegisterUserUseCase(uow, container.password_hasher).execute(
        data.name, data.email, data.password
    )
    return UserResponse.from_domain(user)


@router.post("/token", response_model=TokenResponse)
def login_oauth2(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
):
    """OAuth2 password flow (form-data). `username` er brugerens e-mail."""
    return _login(request, form.username, form.password, uow, container)


@router.post("/login", response_model=TokenResponse)
def login_json(
    request: Request,
    data: LoginRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
):
    """Samme som `/auth/token`, men med JSON-body (nemmere for frontends)."""
    return _login(request, data.email, data.password, uow, container)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    data: RefreshRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
):
    """Byt et refresh token til et nyt token-par. Det gamle refresh token bliver ugyldigt."""
    pair = RefreshTokensUseCase(uow, container.token_service, container.clock).execute(
        data.refresh_token
    )
    return _to_response(pair)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    data: RefreshRequest,
    uow: UnitOfWork = Depends(get_uow),
    container: Container = Depends(get_container),
):
    LogoutUseCase(uow, container.token_service).execute(data.refresh_token)
