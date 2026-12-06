"""Login, token-fornyelse og logout (JWT access + roterende refresh tokens).

Flow:
  1. /auth/token     -> LoginUseCase:   kort access token (15 min) + refresh token (7 dage)
  2. API-kald        -> AuthenticateUseCase: validerer access token pr. request (stateless)
  3. /auth/refresh   -> RefreshTokensUseCase: bytter refresh token til et nyt par (rotation)
  4. /auth/logout    -> LogoutUseCase: tilbagekalder refresh token

Refresh tokens gemmes (som jti) i databasen, så de kan tilbagekaldes. Genbrug af et
allerede brugt refresh token tolkes som tyveri, og ALLE brugerens sessioner lukkes
("refresh token reuse detection").
"""

from dataclasses import dataclass

from application.exceptions import AuthenticationError, InvalidTokenError
from application.ports import (
    PasswordHasher,
    RefreshTokenRecord,
    TokenService,
)
from application.unit_of_work import UnitOfWork
from domain.clock import Clock, utc_now
from domain.entities.user import User
from domain.exceptions import UserNotFoundError
from domain.value_objects import Email, Password, PasswordHash


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int  # sekunder til access token udløber
    token_type: str = "bearer"  # noqa: S105  (OAuth2 token-type, ikke et password)


def _issue_token_pair(uow: UnitOfWork, tokens: TokenService, user: User, clock: Clock) -> TokenPair:
    access = tokens.create_access_token(user.id, user.role)
    refresh = tokens.create_refresh_token(user.id, user.role)
    uow.refresh_tokens.add(RefreshTokenRecord(refresh.jti, user.id, refresh.expires_at))
    return TokenPair(
        access_token=access.token,
        refresh_token=refresh.token,
        expires_in=int((access.expires_at - clock()).total_seconds()),
    )


class LoginUseCase:
    def __init__(
        self,
        uow: UnitOfWork,
        password_hasher: PasswordHasher,
        token_service: TokenService,
        clock: Clock = utc_now,
    ):
        self.uow = uow
        self.password_hasher = password_hasher
        self.token_service = token_service
        self.clock = clock
        self._dummy_hash: PasswordHash | None = None

    def _verify_dummy(self, password: str) -> None:
        """Bruges når e-mailen ikke findes, så svartiden er den samme som ved forkert
        adgangskode. Forhindrer bruger-enumeration via timing-angreb (OWASP A07)."""
        if self._dummy_hash is None:
            self._dummy_hash = self.password_hasher.hash(Password("dummy-password-for-timing"))
        self.password_hasher.verify(password, self._dummy_hash)

    def execute(self, email: str, password: str) -> TokenPair:
        with self.uow:
            user = self.uow.users.get_by_email(Email.normalize(email))
            if user is None:
                self._verify_dummy(password)
                raise AuthenticationError()
            if not self.password_hasher.verify(password, user.password_hash):
                raise AuthenticationError()

            pair = _issue_token_pair(self.uow, self.token_service, user, self.clock)
            self.uow.commit()
            return pair


class AuthenticateUseCase:
    """Finder brugeren bag et access token. Kaldes for hver beskyttet request."""

    def __init__(self, uow: UnitOfWork, token_service: TokenService):
        self.uow = uow
        self.token_service = token_service

    def execute(self, access_token: str) -> User:
        claims = self.token_service.decode(access_token, expected_type="access")
        with self.uow:
            try:
                return self.uow.users.get(claims.user_id)
            except UserNotFoundError:
                raise InvalidTokenError() from None


class RefreshTokensUseCase:
    def __init__(self, uow: UnitOfWork, token_service: TokenService, clock: Clock = utc_now):
        self.uow = uow
        self.token_service = token_service
        self.clock = clock

    def execute(self, refresh_token: str) -> TokenPair:
        claims = self.token_service.decode(refresh_token, expected_type="refresh")
        with self.uow:
            record = self.uow.refresh_tokens.get(claims.jti)
            if record is None:
                raise InvalidTokenError()
            if record.revoked:
                # Genbrug af et roteret token -> muligt tyveri. Luk alle sessioner.
                self.uow.refresh_tokens.revoke_all_for_user(record.user_id)
                self.uow.commit()
                raise InvalidTokenError("Refresh token er allerede brugt - log ind igen")
            if record.expires_at <= self.clock():
                raise InvalidTokenError()

            try:
                user = self.uow.users.get(record.user_id)
            except UserNotFoundError:
                raise InvalidTokenError() from None

            self.uow.refresh_tokens.revoke(record.jti)
            pair = _issue_token_pair(self.uow, self.token_service, user, self.clock)
            self.uow.commit()
            return pair


class LogoutUseCase:
    def __init__(self, uow: UnitOfWork, token_service: TokenService):
        self.uow = uow
        self.token_service = token_service

    def execute(self, refresh_token: str) -> None:
        try:
            claims = self.token_service.decode(refresh_token, expected_type="refresh")
        except InvalidTokenError:
            return  # Logout er idempotent - et ugyldigt token er allerede "logget ud"
        with self.uow:
            self.uow.refresh_tokens.revoke(claims.jti)
            self.uow.commit()
