"""OWASP A01 - Broken Access Control.

Tester at roller og ejerskab håndhæves: uautoriserede brugere afvises, og brugere kan
ikke se/ændre andres data (IDOR).
"""

import pytest

from domain.enums import UserRole
from tests.helpers import event_payload

VENUE = {"name": "Vega", "address": "Enghavevej 40", "capacity": 500}


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("post", "/venues", VENUE),
        ("put", "/venues/1", VENUE),
        ("delete", "/venues/1", None),
        ("post", "/events", {"title": "x"}),
        ("delete", "/events/1", None),
        ("get", "/bookings", None),
        ("post", "/bookings", {"event_id": 1}),
        ("get", "/users/me", None),
        ("get", "/users", None),
        ("patch", "/users/1/role", {"role": "admin"}),
    ],
)
def test_protected_endpoints_reject_anonymous_requests(client, method, path, body):
    kwargs = {"json": body} if body is not None else {}
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == 401


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("post", "/venues", VENUE),
        ("put", "/venues/1", VENUE),
        ("delete", "/venues/1", None),
        ("get", "/users", None),
        ("patch", "/users/1/role", {"role": "admin"}),
    ],
)
def test_customers_are_forbidden_from_admin_and_organizer_actions(
    client, auth_headers, method, path, body
):
    headers, _ = auth_headers(UserRole.CUSTOMER)
    kwargs = {"json": body} if body is not None else {}
    response = getattr(client, method)(path, headers=headers, **kwargs)
    assert response.status_code == 403


def test_customer_cannot_escalate_own_role(client, auth_headers):
    headers, me = auth_headers(UserRole.CUSTOMER)
    response = client.patch(f"/users/{me.id}/role", json={"role": "admin"}, headers=headers)
    assert response.status_code == 403
    assert client.get("/users/me", headers=headers).json()["role"] == "customer"


def test_admin_can_promote_user(client, auth_headers):
    admin_headers, _ = auth_headers(UserRole.ADMIN)
    _, customer = auth_headers(UserRole.CUSTOMER)
    response = client.patch(
        f"/users/{customer.id}/role", json={"role": "organizer"}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["role"] == "organizer"


def test_user_cannot_read_or_cancel_other_users_booking(client, auth_headers):
    org_headers, _ = auth_headers(UserRole.ORGANIZER)
    venue_id = client.post("/venues", json=VENUE, headers=org_headers).json()["id"]
    event_id = client.post("/events", json=event_payload(venue_id), headers=org_headers).json()[
        "id"
    ]

    alice_headers, _ = auth_headers()
    booking_id = client.post(
        "/bookings", json={"event_id": event_id}, headers=alice_headers
    ).json()["id"]

    bob_headers, _ = auth_headers()
    # 404 (ikke 403), så Bob ikke kan se at booking-id'et overhovedet findes.
    assert client.get(f"/bookings/{booking_id}", headers=bob_headers).status_code == 404
    assert client.delete(f"/bookings/{booking_id}", headers=bob_headers).status_code == 404
    assert (
        client.patch(
            f"/bookings/{booking_id}", json={"quantity": 2}, headers=bob_headers
        ).status_code
        == 404
    )
    assert client.get("/bookings", headers=bob_headers).json() == []


def test_organizer_cannot_modify_another_organizers_event(client, auth_headers):
    owner_headers, _ = auth_headers(UserRole.ORGANIZER)
    venue_id = client.post("/venues", json=VENUE, headers=owner_headers).json()["id"]
    event_id = client.post("/events", json=event_payload(venue_id), headers=owner_headers).json()[
        "id"
    ]

    intruder_headers, _ = auth_headers(UserRole.ORGANIZER)
    assert (
        client.put(
            f"/events/{event_id}",
            json=event_payload(venue_id, title="Hacked"),
            headers=intruder_headers,
        ).status_code
        == 403
    )
    assert client.delete(f"/events/{event_id}", headers=intruder_headers).status_code == 403
