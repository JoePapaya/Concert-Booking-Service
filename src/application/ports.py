"""Porte (interfaces) som applikationslaget afhænger af.

Konkrete implementeringer (bcrypt, PyJWT, SQLAlchemy) ligger i infrastrukturlaget.
Det gør use cases testbare med simple fakes og gør det let at skifte teknologi.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from domain.enums import UserRole


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, plain_password: str) -> str: ...

    @abstractmethod
    def verify(self, plain_password: str, password_hash: str) -> bool: ...


@dataclass(frozen=True)
class TokenClaims:
    user_id: int
    role: UserRole
    token_type: str  # "access" eller "refresh"
    jti: str
    expires_at: datetime


@dataclass(frozen=True)
class IssuedToken:
    token: str
    jti: str
    expires_at: datetime


class TokenService(ABC):
    @abstractmethod
    def create_access_token(self, user_id: int, role: UserRole) -> IssuedToken: ...

    @abstractmethod
    def create_refresh_token(self, user_id: int, role: UserRole) -> IssuedToken: ...

    @abstractmethod
    def decode(self, token: str, expected_type: str) -> TokenClaims:
        """Validerer signatur, udløb og token-type. Kaster InvalidTokenError."""


@dataclass
class RefreshTokenRecord:
    jti: str
    user_id: int
    expires_at: datetime
    revoked: bool = False


class RefreshTokenRepository(ABC):
    @abstractmethod
    def add(self, record: RefreshTokenRecord) -> None: ...

    @abstractmethod
    def get(self, jti: str) -> RefreshTokenRecord | None: ...

    @abstractmethod
    def revoke(self, jti: str) -> None: ...

    @abstractmethod
    def revoke_all_for_user(self, user_id: int) -> None: ...
