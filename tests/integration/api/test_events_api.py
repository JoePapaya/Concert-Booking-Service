from datetime import timedelta

import pytest

from domain.enums import UserRole
from tests.helpers import event_payload, future


@pytest.fixture
def organizer(auth_headers):
    return auth_headers(UserRole.ORGANIZER)


@pytest.fixture
def venue_id(client, organizer):
    headers, _ = organizer
    return client.post(
        "/venues",
        json={"name": "Vega", "address": "Enghavevej 40", "capacity": 1500},
        headers=headers,
    ).json()["id"]


def test_event_crud_flow(client, organizer, venue_id):
    headers, user = organizer
    created = client.post("/events", json=event_payload(venue_id), headers=headers)
    assert created.status_code == 201
    event = created.json()
    assert event["capacity"] == 1500  # arver venue'ets kapacitet
    assert event["available_tickets"] == 1500
    assert event["organizer_id"] == user.id

    assert client.get(f"/events/{event['id']}").json()["title"] == "Rockkoncert"

    payload = event_payload(venue_id, start=future(days=40), title="Opdateret", capacity=1000)
    updated = client.put(f"/events/{event['id']}", json=payload, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["title"] == "Opdateret"
    assert updated.json()["capacity"] == 1000

    assert client.delete(f"/events/{event['id']}", headers=headers).status_code == 204
    assert client.get(f"/events/{event['id']}").status_code == 404


def test_overlapping_event_on_same_venue_returns_409(client, organizer, venue_id):
    headers, _ = organizer
    start = future(days=20)
    assert (
        client.post("/events", json=event_payload(venue_id, start), headers=headers).status_code
        == 201
    )

    clash = client.post(
        "/events", json=event_payload(venue_id, start + timedelta(hours=1)), headers=headers
    )
    assert clash.status_code == 409
    assert clash.json()["error"] == "VenueUnavailableError"


def test_event_in_the_past_returns_422(client, organizer, venue_id):
    headers, _ = organizer
    response = client.post(
        "/events", json=event_payload(venue_id, future(days=-2)), headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"] == "PastDateError"


def test_end_before_start_returns_422(client, organizer, venue_id):
    headers, _ = organizer
    response = client.post("/events", json=event_payload(venue_id, hours=-1), headers=headers)
    assert response.status_code == 422


def test_list_events_filtering(client, organizer, venue_id):
    headers, _ = organizer
    client.post("/events", json=event_payload(venue_id, future(days=5)), headers=headers)
    client.post("/events", json=event_payload(venue_id, future(days=50)), headers=headers)

    assert len(client.get("/events", params={"venue_id": venue_id}).json()) == 2
    later = client.get("/events", params={"starts_after": future(days=10).isoformat()}).json()
    assert len(later) == 1
