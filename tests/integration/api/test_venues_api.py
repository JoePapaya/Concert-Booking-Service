from domain.enums import UserRole


def test_create_and_get_venue(client, auth_headers):
    headers, _ = auth_headers(UserRole.ORGANIZER)
    response = client.post(
        "/venues",
        json={"name": "Store Vega", "address": "Enghavevej 40", "capacity": 1500},
        headers=headers,
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Store Vega"
    assert data["capacity"] == 1500

    get_response = client.get(f"/venues/{data['id']}")  # offentligt endpoint
    assert get_response.status_code == 200
    assert get_response.json()["name"] == "Store Vega"


def test_get_unknown_venue_returns_404_with_error_code(client):
    response = client.get("/venues/999")
    assert response.status_code == 404
    assert response.json()["error"] == "VenueNotFoundError"


def test_list_venues_with_pagination(client, auth_headers):
    headers, _ = auth_headers(UserRole.ADMIN)
    for i in range(3):
        client.post(
            "/venues", json={"name": f"V{i}", "address": "Vej", "capacity": 10}, headers=headers
        )

    assert len(client.get("/venues").json()) == 3
    page = client.get("/venues", params={"limit": 2, "offset": 2}).json()
    assert [v["name"] for v in page] == ["V2"]


def test_update_and_delete_venue_as_admin(client, auth_headers):
    headers, _ = auth_headers(UserRole.ADMIN)
    venue_id = client.post(
        "/venues",
        json={"name": "Loppen", "address": "Christiania", "capacity": 300},
        headers=headers,
    ).json()["id"]

    updated = client.put(
        f"/venues/{venue_id}",
        json={"name": "Loppen", "address": "Christiania", "capacity": 350},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["capacity"] == 350

    assert client.delete(f"/venues/{venue_id}", headers=headers).status_code == 204
    assert client.get(f"/venues/{venue_id}").status_code == 404
