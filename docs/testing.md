# Teststrategi og dokumentation

## 1. Testpyramiden

```mermaid
flowchart TB
    E2E["E2E (4)<br/>mod kørende container / cloud"]
    DB["Database-integration (16)<br/>rigtig PostgreSQL, migrationer, samtidighed"]
    API["API-integration + sikkerhed (76)<br/>TestClient, hele HTTP-stakken, in-memory DB"]
    UNIT["Unit (99)<br/>domæne + use cases, ingen IO"]
    E2E --- DB --- API --- UNIT
    style UNIT fill:#dcfce7
    style API fill:#dbeafe
    style DB fill:#fef3c7
    style E2E fill:#fee2e2
```

*Antallet tæller hver parametriseret variant som én test.*

Mange hurtige tests i bunden, få langsomme i toppen. Hele suiten (uden E2E) kører på ca. 4 sekunder.
Det er muligt fordi Clean Architecture-opdelingen gør, at domænet og use cases kan testes med en
`InMemoryUnitOfWork` i stedet for en database.

| Mappe | Type | Hvad testes | Afhængigheder |
|---|---|---|---|
| `tests/unit/domain` | Unit | Entiteter, invarianter, value objects, prisstrategier, factory, overlap-algoritmer | Ingen |
| `tests/unit/application` | Unit | Use cases: forretningsflow, autorisation, token-rotation | In-memory UoW |
| `tests/integration/api` | Integration | HTTP-endpoints: statuskoder, JSON, validering, fejlformat, OpenAPI | FastAPI TestClient + in-memory UoW |
| `tests/security` | Sikkerhed | Adgangskontrol, JWT-angreb, input-validering, rate limiting, headers (OWASP) | TestClient |
| `tests/integration/db` | DB-integration | Repositories, migrationer, constraints, transaktioner, indeks, **samtidighed**, hele stakken mod Postgres | PostgreSQL (`TEST_DATABASE_URL`) |
| `tests/e2e` | End-to-end | Røgtest af en kørende instans over HTTP | Kørende container (`E2E_BASE_URL`) |

## 2. Sådan køres testene

```bash
# Unit + API + sikkerhed (ingen database nødvendig)
poetry run pytest

# Med coverage-rapport (HTML i htmlcov/index.html)
poetry run pytest --cov --cov-report=html

# Kun én kategori
poetry run pytest tests/unit
poetry run pytest tests/security -v

# Database-tests: brug en SEPARAT testdatabase - tabellerne tømmes mellem hver test!
docker compose up -d db
docker compose exec db createdb -U postgres concert_booking_test
export TEST_DATABASE_URL=postgresql+psycopg://postgres:<pw>@localhost:5432/concert_booking_test
poetry run pytest tests/integration/db -v

# E2E mod den kørende stak
docker compose up -d --build
E2E_BASE_URL=http://localhost:8000 E2E_ADMIN_EMAIL=admin@example.com \
E2E_ADMIN_PASSWORD=<ADMIN_PASSWORD fra .env> poetry run pytest tests/e2e -v
```

Testene markeres automatisk: database-tests springes over (`SKIPPED`) hvis `TEST_DATABASE_URL`
ikke er sat, og E2E-tests hvis `E2E_BASE_URL` ikke er sat. I CI er begge sat, så alt køres.

## 3. Resultater

Seneste lokale kørsel (alle kategorier, PostgreSQL 17, Docker):

| Kategori | Antal | Resultat |
|---|---|---|
| Unit (domæne + application) | 99 | ✔ bestået |
| API-integration + sikkerhed | 76 | ✔ bestået |
| Database-integration | 16 | ✔ bestået |
| E2E (mod docker compose) | 4 | ✔ bestået |
| **I alt** | **195** | **✔** |

**Kodedækning:** 94 % line coverage, branch coverage slået til (`pytest --cov`).
CI-pipelinen fejler hvis dækningen falder under 85 % (`--cov-fail-under=85`).

I GitHub Actions gemmes `junit.xml`, `coverage.xml` og HTML-rapporten som artefakter under
hvert pipeline-run, og et resumé vises i job-summary.

## 4. Udvalgte teknikker

### Test-doubles via Dependency Injection
`create_app(container)` tager en container som parameter. API-tests injicerer en container med
`InMemoryUnitOfWork` og bcrypt med lav cost (4 i stedet for 12), så tests er hurtige og isolerede:

```python
@pytest.fixture
def client(container):
    with TestClient(create_app(container)) as c:
        yield c
```

### Styret tid (Clock)
Use cases og `BookingFactory` tager en `clock`-funktion. Tests kan derfor simulere "eventet er
startet" eller "refresh token er udløbet" uden at vente:

```python
CancelBookingUseCase(uow, clock=lambda: future(days=60)).execute(...)
```

### Parametriserede tests
Én testfunktion afprøver mange input, fx at alle beskyttede endpoints afviser anonyme kald:

```python
@pytest.mark.parametrize(("method", "path", "body"), [("post", "/venues", VENUE), ...])
def test_protected_endpoints_reject_anonymous_requests(client, method, path, body): ...
```

### Egenskabstest af algoritme
`test_sweep_line_matches_naive_quadratic_algorithm` genererer 50 tilfældige sæt intervaller og
sammenligner O(n log n)-algoritmen med den naive O(n²)-løsning (orakel).

### Samtidighedstests
`test_concurrency.py` starter 15 tråde (synkroniseret med en `Barrier`, så de rammer databasen
samtidig) mod et event med 3 billetter. Testen er verificeret ved at fjerne rækkelåsen
midlertidigt: så fejler den, fordi der sælges for mange billetter. Tilsvarende for
venue-overlap: uden lås lykkedes 8 af 8 samtidige oprettelser, med lås kun 1.

### Migrationer testes
DB-testene opretter skemaet med `alembic downgrade base` + `alembic upgrade head`, så selve
migrationerne testes begge veje. `alembic check` bekræfter at migrationerne matcher ORM-modellerne.

## 5. TDD-tilgang

Domænereglerne er udviklet test-først: en test beskriver reglen ("man kan ikke booke flere
billetter end der er tilbage"), testen fejler, og derefter implementeres reglen i domænet.
Testnavnene fungerer som en specifikation af forretningsreglerne, fx:

- `test_no_double_booking_for_same_user_and_event`
- `test_venue_cannot_be_double_booked`
- `test_capacity_check_prevents_overselling`
- `test_change_quantity_beyond_capacity_changes_nothing`
- `test_refresh_rotates_token_and_detects_reuse`
