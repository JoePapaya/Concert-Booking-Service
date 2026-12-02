from tests.helpers import DEFAULT_PASSWORD


def register(client, email="kunde@example.com", password=DEFAULT_PASSWORD):
    return client.post(
        "/auth/register", json={"name": "Kunde", "email": email, "password": password}
    )


def test_register_login_and_me(client):
    created = register(client)
    assert created.status_code == 201
    assert created.json()["role"] == "customer"
    assert "password" not in created.json() and "password_hash" not in created.json()

    # OAuth2 password flow (form-data) - det samme som Swagger "Authorize" bruger.
    token = client.post(
        "/auth/token", data={"username": "kunde@example.com", "password": DEFAULT_PASSWORD}
    )
    assert token.status_code == 200
    body = token.json()
    assert body["token_type"] == "bearer"
    assert {"access_token", "refresh_token", "expires_in"} <= body.keys()

    me = client.get("/users/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "kunde@example.com"


def test_json_login_and_refresh_and_logout(client):
    register(client)
    pair = client.post(
        "/auth/login", json={"email": "kunde@example.com", "password": DEFAULT_PASSWORD}
    ).json()

    refreshed = client.post("/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert refreshed.status_code == 200
    new_pair = refreshed.json()

    # Det gamle refresh token er nu brugt og må ikke virke igen.
    assert (
        client.post("/auth/refresh", json={"refresh_token": pair["refresh_token"]}).status_code
        == 401
    )

    register(client, email="anden@example.com")
    other = client.post(
        "/auth/login", json={"email": "anden@example.com", "password": DEFAULT_PASSWORD}
    ).json()
    assert (
        client.post("/auth/logout", json={"refresh_token": other["refresh_token"]}).status_code
        == 204
    )
    assert (
        client.post("/auth/refresh", json={"refresh_token": other["refresh_token"]}).status_code
        == 401
    )
    assert new_pair["access_token"]


def test_duplicate_registration_returns_409(client):
    register(client)
    response = register(client, email="KUNDE@example.com")
    assert response.status_code == 409


def test_wrong_password_returns_401(client):
    register(client)
    response = client.post(
        "/auth/login", json={"email": "kunde@example.com", "password": "forkert-kode-1"}
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Ugyldig e-mail eller adgangskode"


def test_health_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").json()["database"] == "up"


def test_openapi_documentation_is_generated(client):
    schema = client.get("/openapi.json").json()
    assert schema["info"]["title"] == "Concert Booking Service"
    assert "/bookings" in schema["paths"]
    assert "OAuth2PasswordBearer" in schema["components"]["securitySchemes"]
