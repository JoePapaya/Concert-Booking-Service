"""End-to-end røgtest mod en kørende instans (lokal docker compose eller cloud-deployment).

Kører kun når E2E_BASE_URL er sat:
    E2E_BASE_URL=http://localhost:8000 E2E_ADMIN_EMAIL=... E2E_ADMIN_PASSWORD=... pytest tests/e2e

Bruges i CI-pipelinen efter docker-imaget er bygget, og kan bruges efter deployment
for at verificere at cloud-miljøet virker (smoke test).
"""

import os
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest

BASE_URL = os.getenv("E2E_BASE_URL")
ADMIN_EMAIL = os.getenv("E2E_ADMIN_EMAIL")
ADMIN_PASSWORD = os.getenv("E2E_ADMIN_PASSWORD")

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not BASE_URL, reason="E2E_BASE_URL er ikke sat"),
]


@pytest.fixture(scope="module")
def http():
    with httpx.Client(base_url=BASE_URL, timeout=15) as client:
        yield client


def login(http, email, password) -> dict:
    response = http.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_service_is_healthy(http):
    assert http.get("/health").json()["status"] == "ok"
    assert http.get("/health/ready").json()["database"] == "up"


def test_swagger_documentation_is_served(http):
    assert http.get("/docs").status_code == 200
    assert "/bookings" in http.get("/openapi.json").json()["paths"]


def test_customer_can_register_login_and_browse(http):
    email = f"e2e-{uuid.uuid4().hex[:8]}@example.com"
    password = "E2e-test-kode-123"
    created = http.post(
        "/auth/register", json={"name": "E2E", "email": email, "password": password}
    )
    assert created.status_code == 201
    headers = login(http, email, password)
    assert http.get("/users/me", headers=headers).json()["email"] == email
    assert http.get("/events").status_code == 200
    assert http.get("/venues", headers=headers).status_code == 200


@pytest.mark.skipif(not ADMIN_EMAIL, reason="E2E_ADMIN_EMAIL/PASSWORD er ikke sat")
def test_admin_creates_event_and_customer_books(http):
    admin = login(http, ADMIN_EMAIL, ADMIN_PASSWORD)
    suffix = uuid.uuid4().hex[:6]
    venue = http.post(
        "/venues",
        json={"name": f"E2E Venue {suffix}", "address": "Testvej 1", "capacity": 50},
        headers=admin,
    )
    assert venue.status_code == 201, venue.text

    start = datetime.now(UTC) + timedelta(days=60)
    event = http.post(
        "/events",
        json={
            "title": f"E2E Koncert {suffix}",
            "venue_id": venue.json()["id"],
            "start_time": start.isoformat(),
            "end_time": (start + timedelta(hours=2)).isoformat(),
            "ticket_price": 199,
        },
        headers=admin,
    )
    assert event.status_code == 201, event.text

    email = f"e2e-buyer-{suffix}@example.com"
    http.post("/auth/register", json={"name": "Køber", "email": email, "password": "Kode-123456"})
    customer = login(http, email, "Kode-123456")
    booking = http.post(
        "/bookings", json={"event_id": event.json()["id"], "quantity": 2}, headers=customer
    )
    assert booking.status_code == 201, booking.text
    assert booking.json()["status"] == "confirmed"

    cancelled = http.delete(f"/bookings/{booking.json()['id']}", headers=customer)
    assert cancelled.json()["status"] == "cancelled"
