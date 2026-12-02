"""OWASP A03 (Injection), A04 (Insecure Design), A05 (Security Misconfiguration)."""

import pytest

from domain.enums import UserRole
from tests.helpers import DEFAULT_PASSWORD, event_payload


def register(client, **overrides):
    body = {"name": "Kunde", "email": "kunde@example.com", "password": DEFAULT_PASSWORD}
    body.update(overrides)
    return client.post("/auth/register", json=body)


def test_mass_assignment_of_role_is_rejected(client):
    """En angriber må ikke kunne sende "role": "admin" ved oprettelse."""
    response = register(client, role="admin")
    assert response.status_code == 422


@pytest.mark.parametrize(
    "password",
    ["kort1", "a" * 73, "kunbogstaver", "12345678", "æ" * 37],  # æ = 2 bytes -> 74 bytes
)
def test_weak_or_too_long_passwords_are_rejected(client, password):
    assert register(client, password=password).status_code == 422


@pytest.mark.parametrize("email", ["ikke-en-email", "a@", "<script>@x.dk"])
def test_invalid_email_is_rejected(client, email):
    assert register(client, email=email).status_code == 422


def test_sql_injection_payload_is_treated_as_plain_data(client, uow):
    """Alle forespørgsler er parametriserede (SQLAlchemy), så input fortolkes aldrig som SQL."""
    payload = "x'; DROP TABLE users; --"
    response = client.post("/auth/login", json={"email": "a@example.com", "password": payload})
    assert response.status_code == 401

    assert client.get("/venues/1 OR 1=1").status_code == 422  # path-parameter skal være int


@pytest.mark.parametrize(
    "overrides",
    [
        {"ticket_price": -1},
        {"ticket_price": 10**9},
        {"capacity": 0},
        {"title": ""},
        {"title": "x" * 201},
        {"venue_id": "abc"},
        {"unknown_field": True},
    ],
)
def test_event_input_validation(client, auth_headers, overrides):
    headers, _ = auth_headers(UserRole.ADMIN)
    venue_id = client.post(
        "/venues", json={"name": "V", "address": "Vej", "capacity": 10}, headers=headers
    ).json()["id"]
    payload = event_payload(venue_id)
    payload.update(overrides)
    response = client.post("/events", json=payload, headers=headers)
    assert response.status_code == 422


@pytest.mark.parametrize("quantity", [0, -5, 11, 10_000])
def test_booking_quantity_limits(client, auth_headers, quantity):
    headers, _ = auth_headers()
    response = client.post("/bookings", json={"event_id": 1, "quantity": quantity}, headers=headers)
    assert response.status_code == 422


def test_pagination_limit_is_capped(client):
    assert client.get("/events", params={"limit": 10_000}).status_code == 422


def test_security_headers_are_present(client):
    headers = client.get("/health").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in headers["Content-Security-Policy"]
    assert "X-Request-ID" in headers


def test_auth_responses_are_not_cached(client):
    response = register(client)
    assert response.headers["Cache-Control"] == "no-store"


def test_unhandled_errors_do_not_leak_internals(container):
    from fastapi.testclient import TestClient

    from api.app import create_app

    app = create_app(container)

    @app.get("/boom")
    def boom():
        raise RuntimeError("hemmelig intern detalje: password=1234")

    with TestClient(app, raise_server_exceptions=False) as c:
        response = c.get("/boom")
    assert response.status_code == 500
    assert "hemmelig" not in response.text
    assert response.json()["error"] == "InternalServerError"
