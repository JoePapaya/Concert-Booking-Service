import pytest

from domain.enums import UserRole
from tests.helpers import event_payload


@pytest.fixture
def event_id(client, auth_headers):
    headers, _ = auth_headers(UserRole.ORGANIZER)
    venue_id = client.post(
        "/venues",
        json={"name": "Vega", "address": "Enghavevej 40", "capacity": 500},
        headers=headers,
    ).json()["id"]
    return client.post(
        "/events", json=event_payload(venue_id, capacity=3, ticket_price=250), headers=headers
    ).json()["id"]


def test_full_booking_lifecycle(client, auth_headers, event_id):
    headers, user = auth_headers()

    created = client.post("/bookings", json={"event_id": event_id, "quantity": 2}, headers=headers)
    assert created.status_code == 201
    booking = created.json()
    assert booking["user_id"] == user.id
    assert booking["total_price"] == 500.0
    assert booking["status"] == "confirmed"
    assert client.get(f"/events/{event_id}").json()["available_tickets"] == 1

    assert client.get(f"/bookings/{booking['id']}", headers=headers).json()["id"] == booking["id"]
    assert len(client.get("/bookings", headers=headers).json()) == 1

    patched = client.patch(f"/bookings/{booking['id']}", json={"quantity": 3}, headers=headers)
    assert patched.status_code == 200
    assert patched.json()["total_price"] == 750.0

    cancelled = client.delete(f"/bookings/{booking['id']}", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert client.get(f"/events/{event_id}").json()["available_tickets"] == 3


def test_sold_out_returns_409(client, auth_headers, event_id):
    headers, _ = auth_headers()
    client.post("/bookings", json={"event_id": event_id, "quantity": 3}, headers=headers)

    other_headers, _ = auth_headers()
    response = client.post("/bookings", json={"event_id": event_id}, headers=other_headers)
    assert response.status_code == 409
    assert response.json()["error"] == "SoldOutError"


def test_double_booking_returns_409(client, auth_headers, event_id):
    headers, _ = auth_headers()
    client.post("/bookings", json={"event_id": event_id}, headers=headers)
    response = client.post("/bookings", json={"event_id": event_id}, headers=headers)
    assert response.status_code == 409
    assert response.json()["error"] == "DuplicateBookingError"


def test_booking_requires_login(client, event_id):
    response = client.post("/bookings", json={"event_id": event_id})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_booking_unknown_event_returns_404(client, auth_headers):
    headers, _ = auth_headers()
    assert client.post("/bookings", json={"event_id": 999}, headers=headers).status_code == 404
