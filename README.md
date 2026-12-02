# Concert Booking Service

Cloudbaseret event booking-løsning i Python. Udviklet som 4. semesters valgfagsprojekt (30 ECTS).

> **Problemformulering:** Hvordan kan der designes, udvikles, testes og deployeres en cloudbaseret
> event booking-løsning i Python, der understøtter sikker brugerhåndtering, REST-baseret
> kommunikation og automatiseret softwareleverance?

| Område | Teknologi |
|---|---|
| Sprog / API | Python 3.14, FastAPI, Pydantic v2 (OpenAPI/Swagger genereres automatisk) |
| Database | PostgreSQL 17, SQLAlchemy 2 (ORM), Alembic (migrationer) |
| Sikkerhed | JWT (access + roterende refresh tokens), OAuth2 password flow, bcrypt, RBAC |
| Arkitektur | Clean Architecture / DDD, Repository, Unit of Work, Factory, Strategy |
| Test | pytest: unit, API-integration, sikkerhed, PostgreSQL-integration, samtidighed, E2E |
| Container | Docker (multi-stage, non-root), docker compose, Kubernetes-manifests |
| CI/CD | GitHub Actions: lint → test → SCA/SAST → build → container-scan → E2E → k8s → push → deploy |
| Cloud | Azure Container Apps + Azure Database for PostgreSQL (OIDC-baseret deploy) |

## Funktionalitet

- **Brugere & roller:** `customer` booker billetter, `organizer` opretter venues og egne events, `admin` må alt (inkl. rolletildeling).
- **Venues & events:** CRUD. Et venue kan ikke dobbeltbookes – overlappende events på samme venue afvises (interval-overlap-tjek).
- **Bookinger:** book 1–10 billetter, ændr antal, annullér. Kapacitetstjek forhindrer oversalg – også ved samtidige requests (rækkelåsning). Ingen dobbeltbooking pr. bruger/event.
- **Prisberegning:** udskiftelig prisstrategi (`standard`, `early_bird` −20 % ≥ 14 dage før, `last_minute` +10 % < 24 t før).

## Kom i gang

### Med Docker (anbefalet)

```bash
cp .env.example .env          # udfyld JWT_SECRET, POSTGRES_PASSWORD og ADMIN_PASSWORD
docker compose up --build
```

Åbn **http://localhost:8000/docs**, klik **Authorize** og log ind med `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

> Har du en gammel database-volume fra før? Den nye compose-fil bruger volumen `pgdata`,
> så den gamle (`postgres_data`) bliver ikke rørt.

### Lokalt uden Docker (kun API'et)

```bash
poetry install
docker compose up -d db                 # kun databasen
poetry run alembic upgrade head         # opret tabeller
poetry run uvicorn main:app --reload
```

## Tests

```bash
poetry run pytest                                   # unit + API + sikkerhed (ingen DB nødvendig)
poetry run pytest --cov                             # med kodedækning

# Database-integrationstests (kræver en tom testdatabase - tabellerne tømmes!)
export TEST_DATABASE_URL=postgresql+psycopg://postgres:<pw>@localhost:5432/concert_booking_test
poetry run pytest tests/integration/db

# End-to-end mod en kørende instans
E2E_BASE_URL=http://localhost:8000 E2E_ADMIN_EMAIL=... E2E_ADMIN_PASSWORD=... poetry run pytest tests/e2e
```

Status ved seneste kørsel: **195 tests bestået (inkl. database- og E2E-tests), 94 % line coverage** (se [docs/testing.md](docs/testing.md)).

### Kodekvalitet og sikkerhedsscanning

```bash
poetry run ruff check . && poetry run ruff format --check .   # lint + formatering
poetry run bandit -c pyproject.toml -r src                    # SAST
poetry run pip-audit                                          # kendte sårbarheder i afhængigheder
```

## Projektstruktur

```
src/
├── domain/           # Entiteter, value objects, forretningsregler, repository-interfaces (ingen frameworks)
│   ├── strategies/   # Strategy pattern: prisberegning
│   ├── availability.py   # Interval-overlap-algoritmer (O(n) og O(n log n) sweep line)
│   └── booking_factory.py
├── application/      # Use cases, Unit of Work-interface, porte, autorisationsregler
├── infrastructure/   # SQLAlchemy, repositories (Postgres + in-memory), bcrypt, JWT, config
└── api/              # FastAPI: routers, schemas (DTO'er), DI-container, fejlhåndtering, middleware
alembic/              # Databasemigrationer
tests/                # unit/ integration/api/ integration/db/ security/ e2e/
k8s/                  # Kubernetes-manifests (Deployment, Service, HPA, Job, StatefulSet)
infra/                # Azure-opsætning (az CLI)
docs/                 # Arkitektur, sikkerhed (OWASP), test, deployment, algoritmer
```

## Dokumentation

| Dokument | Indhold |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Lag, afhængigheder, design patterns, datamodel, sekvensdiagrammer, teknologivalg |
| [docs/security.md](docs/security.md) | Auth-flow, RBAC, OWASP Top 10-gennemgang, secrets-håndtering |
| [docs/testing.md](docs/testing.md) | Teststrategi, testtyper, hvordan man kører dem, coverage |
| [docs/deployment.md](docs/deployment.md) | Docker, Kubernetes, Azure, CI/CD-pipeline, skalering |
| [docs/algorithms.md](docs/algorithms.md) | Kompleksitetsanalyse af bookingkonflikt- og kapacitetstjek |

## API-overblik

| Metode | Endpoint | Adgang |
|---|---|---|
| POST | `/auth/register` | offentlig |
| POST | `/auth/token` · `/auth/login` | offentlig (rate-limited) |
| POST | `/auth/refresh` · `/auth/logout` | refresh token |
| GET | `/users/me` | logget ind |
| GET · PATCH | `/users` · `/users/{id}/role` | admin |
| GET | `/venues` · `/venues/{id}` · `/events` · `/events/{id}` | offentlig |
| POST | `/venues` · `/events` | organizer, admin |
| PUT · DELETE | `/events/{id}` | ejer (organizer) eller admin |
| PUT · DELETE | `/venues/{id}` | admin |
| POST · GET | `/bookings` | logget ind (ser egne; admin ser alle) |
| GET · PATCH · DELETE | `/bookings/{id}` | ejer eller admin |
| GET | `/health` · `/health/ready` | offentlig (liveness/readiness) |
