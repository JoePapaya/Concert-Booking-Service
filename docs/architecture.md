# Arkitektur

## 1. Overblik: Clean Architecture

Systemet er opdelt i fire lag. **Afhængigheder peger kun indad** – domænet kender ikke til
FastAPI, SQLAlchemy eller Azure. Det er *Dependency Inversion*: de indre lag definerer
interfaces (porte), og de ydre lag implementerer dem (adaptere).

```mermaid
flowchart TB
    subgraph API["api/ (præsentation)"]
        R[Routers]:::api
        S[Schemas / DTO'er]:::api
        C[Container<br/>composition root]:::api
        EH[Error handlers<br/>+ middleware]:::api
    end
    subgraph APP["application/ (use cases)"]
        UC[Use cases]:::app
        UOW[UnitOfWork-interface]:::app
        P[Porte: PasswordHasher,<br/>TokenService]:::app
        AZ[Autorisationsregler]:::app
    end
    subgraph DOM["domain/ (forretningslogik)"]
        E[Entiteter: Venue, Event,<br/>Booking, User]:::dom
        VO[Value objects:<br/>TicketPrice, TimeSlot,<br/>Email, Name, Password, PasswordHash,<br/>TicketQuantity, BookingNumber]:::dom
        F[BookingFactory]:::dom
        ST[Prisstrategier]:::dom
        RI[Repository-interfaces]:::dom
        AV[availability.py]:::dom
    end
    subgraph INF["infrastructure/ (teknik)"]
        PG[Postgres-repositories<br/>+ SqlAlchemyUnitOfWork]:::inf
        MEM[In-memory repositories<br/>+ InMemoryUnitOfWork]:::inf
        SEC[Bcrypt, JWT,<br/>rate limiter]:::inf
        CFG[Config / database]:::inf
    end

    R --> UC
    C --> PG & SEC
    UC --> UOW & P & E & F & AZ
    F --> ST & E
    UOW --> RI
    PG -. implementerer .-> UOW & RI
    MEM -. implementerer .-> UOW & RI
    SEC -. implementerer .-> P

    classDef api fill:#dbeafe,stroke:#1e40af
    classDef app fill:#dcfce7,stroke:#166534
    classDef dom fill:#fef3c7,stroke:#92400e
    classDef inf fill:#f3e8ff,stroke:#6b21a8
```

| Lag | Ansvar | Må afhænge af |
|---|---|---|
| `domain` | Entiteter, invarianter, forretningsregler, repository-*interfaces* | intet (kun standardbiblioteket) |
| `application` | Use cases (én klasse pr. handling), transaktioner, autorisation | `domain` |
| `infrastructure` | Database, ORM, hashing, tokens, konfiguration | `domain`, `application` |
| `api` | HTTP, validering af input, mapping til/fra JSON, DI | alle |

**Gevinst i praksis:** Samme use cases køres i tests mod `InMemoryUnitOfWork` (millisekunder,
ingen database) og i produktion mod PostgreSQL – uden at én linje i use casen ændres.
API-tests udskifter blot containeren: `create_app(test_container)`.

## 2. Domænemodel

```mermaid
classDiagram
    class Venue {
      +int id
      +str name
      +str address
      +int capacity
      +update()
    }
    class Event {
      +int id
      +str title
      +TimeSlot time_slot
      +TicketPrice ticket_price
      +int capacity
      +int tickets_sold
      +int organizer_id
      +available_tickets()
      +reserve_tickets(qty)
      +release_tickets(qty)
      +has_started(now)
    }
    class Booking {
      +int id
      +BookingNumber booking_number
      +TicketQuantity quantity
      +TicketPrice unit_price
      +BookingStatus status
      +total_price()
      +cancel(event, now)
      +change_quantity(n, event, now)
    }
    class User {
      +int id
      +Name name
      +Email email
      +PasswordHash password_hash
      +UserRole role
      +change_role()
    }
    class TicketPrice {
      <<value object>>
      +Decimal amount
      +str currency
    }
    class TimeSlot {
      <<value object>>
      +datetime start
      +datetime end
      +overlaps(other)
    }
    class Email {
      <<value object>>
      +str value
      +normalize(raw)
    }
    class Name {
      <<value object>>
      +str value
    }
    class PasswordHash {
      <<value object>>
      +str value
    }
    class TicketQuantity {
      <<value object>>
      +int value
    }
    class BookingNumber {
      <<value object>>
      +str value
      +generate()
    }
    Venue "1" --> "*" Event : huser
    Event "1" --> "*" Booking : har
    User "1" --> "*" Booking : ejer
    User "1" --> "*" Event : arrangerer
    Event *-- TicketPrice
    Booking *-- TicketPrice
    Booking *-- TicketQuantity
    Booking *-- BookingNumber
    Event *-- TimeSlot
    User *-- Name
    User *-- Email
    User *-- PasswordHash
```

**Entiteter vs. value objects:** Entiteter (Venue, Event, Booking, User) har identitet (`id`)
og sammenlignes på id. Value objects (`TicketPrice`, `TimeSlot`, `Email`, `Name`, `Password`, `PasswordHash`,
`TicketQuantity`, `BookingNumber`) er immutable
(`@dataclass(frozen=True)`), valideres ved oprettelse og sammenlignes på værdi.

**Aggregate:** `Event` ejer invarianten `0 ≤ tickets_sold ≤ capacity`. Billetbeholdningen kan
kun ændres via `reserve_tickets` / `release_tickets`, så reglen ikke kan omgås. Prisen pr.
billet "fryses" i `Booking.unit_price`, så senere prisændringer ikke påvirker købte billetter.

**OOP-principper:** *Indkapsling* (private felter + read-only properties; ændringer kun via
metoder der validerer), *komposition* (Event består af TimeSlot og TicketPrice),
*arv/polymorfi* (exception-hierarkiet, prisstrategierne og repository-interfacene).

## 3. Design patterns

| Pattern | Hvor | Hvorfor |
|---|---|---|
| **Repository** | `domain/repositories/*` (interfaces), `infrastructure/repositories/*` | Domænet taler med "en samling" – ikke SQL. To implementeringer: Postgres og in-memory. |
| **Unit of Work** | `application/unit_of_work.py`, `infrastructure/unit_of_work.py` | Én transaktion pr. use case. En booking + opdatering af billetbeholdning committes atomart eller slet ikke. |
| **Factory** | `domain/booking_factory.py` | Samler al logik for at skabe en *gyldig* booking: tidstjek, pris, kapacitet, bookingnummer. |
| **Strategy** | `domain/strategies/pris_beregner_strategi.py` | Prisregler kan udskiftes via konfiguration (`PRICING_STRATEGY`) uden kodeændringer (Open/Closed). |
| **Dependency Injection / Composition root** | `api/container.py`, `api/dependencies.py` | Ét sted bestemmer konkrete implementeringer; tests injicerer fakes. |
| **Application factory** | `api/app.py` → `create_app()` | Gør det muligt at lave isolerede app-instanser i tests. |
| **Command object** | `EventData` | Samler input til use cases i et typet, immutable objekt. |

## 4. Exception-hierarki

```mermaid
flowchart LR
    DE[DomainError] --> DV[DomainValidationError<br/>→ 422]
    DE --> NF[NotFoundError<br/>→ 404]
    DE --> CF[ConflictError<br/>→ 409]
    DV --> a1[EmptyNameError, CapacityError,<br/>InvalidTimeRangeError, PastDateError, ...]
    NF --> a2[VenueNotFoundError, EventNotFoundError,<br/>BookingNotFoundError, UserNotFoundError]
    CF --> a3[SoldOutError, DuplicateBookingError,<br/>VenueUnavailableError, EventHasBookingsError, ...]
    AE[ApplicationError] --> au[AuthenticationError / InvalidTokenError → 401]
    AE --> az[AuthorizationError → 403]
    IE[InfrastructureError] --> pc[PersistenceConflictError → 409]
    IE --> du[DatabaseUnavailableError → 503]
```

Domæne, applikation og infrastruktur har hver deres rod-exception. API-laget oversætter
**kategorien** til en HTTP-statuskode ét centralt sted (`api/error_handlers.py`), så nye
fejltyper automatisk får korrekt status. Tekniske databasefejl (fx `IntegrityError`) oversættes
i `SqlAlchemyUnitOfWork`, så de øvre lag aldrig ser SQLAlchemy-exceptions. Uventede fejl giver
et generisk 500-svar uden stacktrace (detaljerne logges server-side).

## 5. Datamodel (PostgreSQL)

```mermaid
erDiagram
    users ||--o{ events : "organizer_id"
    users ||--o{ bookings : "user_id"
    users ||--o{ refresh_tokens : "user_id"
    venues ||--o{ events : "venue_id"
    events ||--o{ bookings : "event_id"

    users { int id PK
            varchar email UK
            varchar password_hash
            varchar role "CHECK customer|organizer|admin" }
    venues { int id PK
             varchar name
             varchar address
             int capacity "CHECK > 0" }
    events { int id PK
             int venue_id FK
             int organizer_id FK
             timestamptz start_time
             timestamptz end_time "CHECK end > start"
             numeric ticket_price "CHECK >= 0"
             int capacity
             int tickets_sold "CHECK 0..capacity" }
    bookings { int id PK
               varchar booking_number UK
               int event_id FK
               int user_id FK
               int quantity "CHECK 1..10"
               numeric unit_price
               varchar status
               timestamptz booking_date }
    refresh_tokens { int id PK
                     varchar jti UK
                     int user_id FK
                     timestamptz expires_at
                     bool revoked }
```

**Forretningsregler håndhæves to steder ("defense in depth"):** i domænet (giver pæne fejlbeskeder)
*og* i databasen via constraints (sidste forsvarslinje hvis koden har en fejl):

- `ck_events_tickets_sold` – oversalg er umuligt på database-niveau.
- `uq_bookings_active_user_event` – *partielt* unikt indeks `(user_id, event_id) WHERE status = 'confirmed'`: højst én aktiv booking pr. bruger og event, men annullerede bookinger tæller ikke.
- `ix_events_venue_start (venue_id, start_time)` – indeks til overlap-forespørgslen.
- Tider gemmes som `timestamptz` (UTC); beløb som `numeric(10,2)` (aldrig float).

## 6. Sekvens: opret booking

```mermaid
sequenceDiagram
    autonumber
    actor K as Kunde
    participant API as FastAPI router
    participant Auth as AuthenticateUseCase
    participant UC as CreateBookingUseCase
    participant UoW as SqlAlchemyUnitOfWork
    participant F as BookingFactory
    participant DB as PostgreSQL

    K->>API: POST /bookings {event_id, quantity}<br/>Authorization: Bearer <JWT>
    API->>API: Pydantic-validering (quantity 1..10, ingen ukendte felter)
    API->>Auth: verificér JWT (signatur, udløb, type=access)
    Auth->>DB: SELECT user
    API->>UC: execute(actor, event_id, quantity)
    UC->>UoW: with uow (BEGIN)
    UC->>DB: SELECT event ... FOR UPDATE (låser rækken)
    UC->>DB: findes aktiv booking for (user, event)?
    alt allerede booket
        UC-->>API: DuplicateBookingError → 409
    end
    UC->>F: create_booking(event, user, qty)
    F->>F: tjek eventet ikke er startet<br/>pris = strategi.beregn_pris(...)<br/>event.reserve_tickets(qty)
    alt ikke nok billetter
        F-->>API: SoldOutError → 409 (ROLLBACK)
    end
    UC->>DB: INSERT booking, UPDATE events.tickets_sold
    UC->>UoW: commit() (COMMIT - frigiver låsen)
    API-->>K: 201 Created {booking_number, total_price, ...}
```

**Samtidighed:** `SELECT ... FOR UPDATE` serialiserer bookinger *til samme event*, så to
samtidige køb ikke begge kan læse "1 billet tilbage". Bookinger til forskellige events blokerer
ikke hinanden. Testen `tests/integration/db/test_concurrency.py` starter 15 samtidige købere
mod 3 billetter og verificerer at præcis 3 lykkes (og testen fejler hvis låsen fjernes).

Samme princip bruges ved oprettelse/flytning af events: venue-rækken låses, så to arrangører
der *samtidig* opretter overlappende events på samme venue ikke begge kan passere
overlap-tjekket (`test_concurrent_overlapping_events_on_same_venue`).
Låserækkefølgen er altid *event → venue*, og ingen use case låser i modsat rækkefølge,
så der kan ikke opstå deadlocks.

## 7. Teknologivalg og begrundelser

| Valg | Alternativer | Begrundelse |
|---|---|---|
| **FastAPI** | Flask, Django REST | Type hints → automatisk validering og OpenAPI-dokumentation; indbygget DI (`Depends`) og OAuth2-hjælpere. |
| **PostgreSQL** | MySQL, MongoDB | Relationelle data med stærke invarianter (FK, CHECK, partielle indeks), transaktioner og rækkelåse. Managed i Azure. |
| **SQLAlchemy 2 + Alembic** | Rå SQL, Django ORM | Parametriserede forespørgsler (beskytter mod SQL injection), versionsstyrede migrationer, uafhængigt af web-framework. |
| **Synkron SQLAlchemy** | async (asyncpg) | Enklere kode og tests. FastAPI kører `def`-endpoints i en trådpulje, hvilket er rigeligt for denne belastning. |
| **JWT + refresh tokens i DB** | Server-side sessions | Access tokens valideres uden DB-opslag (stateless → skalerbart). Refresh tokens i DB giver mulighed for logout/tilbagekaldelse. |
| **bcrypt** | argon2id | Velafprøvet, understøttet direkte, justerbar cost. Argon2id er nyere og anbefales af OWASP – oplagt videreudvikling. |
| **Poetry** | pip + requirements.txt | Låste versioner (`poetry.lock`) → reproducerbare builds lokalt, i CI og i Docker. |
| **Azure Container Apps** | App Service, AKS | Serverless containere med autoskalering (inkl. scale-rules), revisions og managed ingress/TLS – uden at drive en Kubernetes-klynge selv. |
| **GitHub Actions + GHCR** | Azure DevOps, ACR | Samme platform som koden; OIDC til Azure (ingen gemte passwords). |

## 8. Kendte begrænsninger og videreudvikling

- **Rate limiting** ligger i hukommelsen pr. instans. Ved flere replikaer bør tælleren flyttes til Redis eller en API-gateway.
- **Venue-overlap i databasen:** overlap forhindres i applikationen (med rækkelås). Et ekstra forsvarslag kunne være en PostgreSQL *exclusion constraint* (`EXCLUDE USING gist (venue_id WITH =, tstzrange(start_time, end_time) WITH &&)`), som kræver udvidelsen `btree_gist`.
- **Pagination** er limit/offset; ved meget store tabeller er keyset-pagination hurtigere.
- **Domæne-events** (fx "BookingConfirmed" → send e-mail) via en message bus (Percival & Gregory kap. 8–9) er ikke implementeret.
- **Password-hashing** kunne opgraderes til argon2id med automatisk re-hash ved login.
