import uuid
from datetime import UTC, datetime, timedelta

import jwt

from application.exceptions import InvalidTokenError
from application.ports import IssuedToken, TokenClaims, TokenService
from domain.enums import UserRole

ISSUER = "concert-booking-service"


class JwtTokenService(TokenService):
    """Signerede JWT'er (HS256). Access tokens er kortlivede og stateless; refresh tokens
    har et `jti` (unikt id), som gemmes i databasen så de kan tilbagekaldes."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_expires_minutes: int = 15,
        refresh_expires_days: int = 7,
    ):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_ttl = timedelta(minutes=access_expires_minutes)
        self.refresh_ttl = timedelta(days=refresh_expires_days)

    def _issue(self, user_id: int, role: UserRole, token_type: str, ttl: timedelta) -> IssuedToken:
        now = datetime.now(UTC)
        expires_at = now + ttl
        jti = uuid.uuid4().hex
        payload = {
            "sub": str(user_id),
            "role": UserRole(role).value,
            "type": token_type,
            "jti": jti,
            "iss": ISSUER,
            "iat": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
        }
        token = jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
        return IssuedToken(token=token, jti=jti, expires_at=expires_at)

    def create_access_token(self, user_id: int, role: UserRole) -> IssuedToken:
        return self._issue(user_id, role, "access", self.access_ttl)

    def create_refresh_token(self, user_id: int, role: UserRole) -> IssuedToken:
        return self._issue(user_id, role, "refresh", self.refresh_ttl)

    def decode(self, token: str, expected_type: str) -> TokenClaims:
        try:
            payload = jwt.decode(
                token,
                self.secret_key,
                # Algoritmen låses eksplicit - forhindrer "alg=none"/algoritme-forvirring.
                algorithms=[self.algorithm],
                issuer=ISSUER,
                options={"require": ["exp", "iat", "sub", "jti", "type", "iss"]},
            )
            if payload["type"] != expected_type:
                raise InvalidTokenError()
            return TokenClaims(
                user_id=int(payload["sub"]),
                role=UserRole(payload["role"]),
                token_type=payload["type"],
                jti=payload["jti"],
                expires_at=datetime.fromtimestamp(payload["exp"], UTC),
            )
        except jwt.PyJWTError, KeyError, ValueError:
            raise InvalidTokenError() from None
