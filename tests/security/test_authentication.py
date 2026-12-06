"""OWASP A02 (Cryptographic Failures) og A07 (Identification & Authentication Failures)."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from domain.enums import UserRole
from tests.conftest import TEST_SECRET
from tests.helpers import DEFAULT_PASSWORD


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def forge(payload: dict, secret: str = TEST_SECRET, algorithm: str = "HS256") -> str:
    base = {
        "sub": "1",
        "role": "admin",
        "type": "access",
        "jti": "x",
        "iss": "concert-booking-service",
        "iat": int(datetime.now(UTC).timestamp()),
        "exp": int((datetime.now(UTC) + timedelta(minutes=5)).timestamp()),
    }
    base.update(payload)
    return jwt.encode(base, secret, algorithm=algorithm)


def test_token_signed_with_wrong_secret_is_rejected(client, make_user):
    make_user(UserRole.ADMIN)
    token = forge({}, secret="angriberens-egen-noegle-" + "y" * 30)
    assert client.get("/users/me", headers=bearer(token)).status_code == 401


def test_unsigned_alg_none_token_is_rejected(client, make_user):
    make_user(UserRole.ADMIN)
    token = jwt.encode({"sub": "1", "type": "access"}, key=None, algorithm="none")
    assert client.get("/users/me", headers=bearer(token)).status_code == 401


def test_expired_token_is_rejected(client, make_user):
    make_user()
    token = forge({"exp": int((datetime.now(UTC) - timedelta(minutes=1)).timestamp())})
    assert client.get("/users/me", headers=bearer(token)).status_code == 401


def test_refresh_token_is_not_accepted_as_access_token(client, make_user):
    make_user()
    assert client.get("/users/me", headers=bearer(forge({"type": "refresh"}))).status_code == 401


def test_token_for_deleted_or_unknown_user_is_rejected(client):
    assert client.get("/users/me", headers=bearer(forge({"sub": "12345"}))).status_code == 401


@pytest.mark.parametrize("header", ["Bearer", "Basic abc", "Bearer ", "token123"])
def test_malformed_authorization_header(client, header):
    assert client.get("/users/me", headers={"Authorization": header}).status_code == 401


def test_role_in_token_is_not_trusted_over_database(client, make_user, token_service):
    """Selv hvis en token påstår 'admin', afgøres rollen af databasen."""
    customer = make_user(UserRole.CUSTOMER)
    token = forge({"sub": str(customer.id), "role": "admin"})
    assert client.get("/users", headers=bearer(token)).status_code == 403


def test_passwords_are_stored_hashed_with_bcrypt(client, uow):
    client.post(
        "/auth/register",
        json={"name": "A", "email": "a@example.com", "password": DEFAULT_PASSWORD},
    )
    stored = uow.users.get_by_email("a@example.com").password_hash.value
    assert stored != DEFAULT_PASSWORD
    assert stored.startswith("$2b$")


def test_login_is_rate_limited(client, make_user):
    make_user(email="offer@example.com")
    for _ in range(5):
        response = client.post(
            "/auth/login", json={"email": "offer@example.com", "password": "gaet-kode-1"}
        )
        assert response.status_code == 401
    blocked = client.post(
        "/auth/login", json={"email": "offer@example.com", "password": DEFAULT_PASSWORD}
    )
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
