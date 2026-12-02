"""Hele stakken: HTTP -> FastAPI -> use cases -> SQLAlchemy -> PostgreSQL."""

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from application.user_use_cases import EnsureAdminUseCase
from domain.enums import UserRole
from tests.helpers import DEFAULT_PASSWORD, event_payload


@pytest.fixture
def pg_client(pg_container):
    with TestClient(create_app(pg_container)) as c:
        yield c


def login(client, email):
    r = client.post("/auth/login", json={"email": email, "password": DEFAULT_PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_complete_flow_against_postgres(pg_client, pg_container):
    EnsureAdminUseCase(pg_container.uow_factory(), pg_container.password_hasher).execute(
        "Admin", "admin@example.com", DEFAULT_PASSWORD
    )
    admin = login(pg_client, "admin@example.com")

    # Kunde registrerer sig og bliver forfremmet til arrangør af admin
    org = pg_client.post(
        "/auth/register",
        json={"name": "Arrangør", "email": "org@example.com", "password": DEFAULT_PASSWORD},
    ).json()
    promoted = pg_client.patch(
        f"/users/{org['id']}/role", json={"role": "organizer"}, headers=admin
    )
    assert promoted.json()["role"] == UserRole.ORGANIZER
    organizer = login(pg_client, "org@example.com")

    venue = pg_client.post(
        "/venues",
        json={"name": "Vega", "address": "Enghavevej 40", "capacity": 1500},
        headers=organizer,
    ).json()
    event = pg_client.post(
        "/events", json=event_payload(venue["id"], capacity=2), headers=organizer
    ).json()

    pg_client.post(
        "/auth/register",
        json={"name": "Kunde", "email": "kunde@example.com", "password": DEFAULT_PASSWORD},
    )
    customer = login(pg_client, "kunde@example.com")

    booking = pg_client.post(
        "/bookings", json={"event_id": event["id"], "quantity": 2}, headers=customer
    )
    assert booking.status_code == 201
    assert pg_client.get(f"/events/{event['id']}").json()["available_tickets"] == 0

    sold_out = pg_client.post("/bookings", json={"event_id": event["id"]}, headers=admin)
    assert sold_out.status_code == 409

    # Event med aktive bookinger kan ikke slettes; venue med events kan ikke slettes
    assert pg_client.delete(f"/events/{event['id']}", headers=organizer).status_code == 409
    assert pg_client.delete(f"/venues/{venue['id']}", headers=admin).status_code == 409

    cancelled = pg_client.delete(f"/bookings/{booking.json()['id']}", headers=customer)
    assert cancelled.json()["status"] == "cancelled"
    assert pg_client.get(f"/events/{event['id']}").json()["available_tickets"] == 2


def test_readiness_probe_checks_database(pg_client):
    assert pg_client.get("/health/ready").json() == {"status": "ok", "database": "up"}
