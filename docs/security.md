# Sikkerhed

## 1. Autentifikation (hvem er du?)

**OAuth2 password flow med JWT** (FastAPI's `OAuth2PasswordBearer`):

```mermaid
sequenceDiagram
    actor U as Bruger
    participant A as API
    participant DB as PostgreSQL
    U->>A: POST /auth/token (e-mail + adgangskode)
    A->>A: rate limit (5 forsøg / 60 s pr. IP+e-mail)
    A->>DB: hent bruger, bcrypt.verify()
    A->>DB: gem refresh token-id (jti)
    A-->>U: access token (15 min) + refresh token (7 dage)
    U->>A: GET /bookings  Authorization: Bearer <access>
    A->>A: verificér signatur, exp, iss, type=access
    A-->>U: 200
    Note over U,A: 15 min senere: access token udløbet
    U->>A: POST /auth/refresh {refresh_token}
    A->>DB: er jti gyldig og ikke brugt?
    A->>DB: markér gammel jti brugt, gem ny
    A-->>U: nyt token-par (rotation)
```

| Mekanisme | Implementering | Formål |
|---|---|---|
| Password-hashing | bcrypt, cost 12, unikt salt pr. bruger (`infrastructure/sikkerhed/password_hasher.py`) | Lækket database afslører ikke adgangskoder; brute force er dyrt |
| Kort access token | JWT HS256, 15 min, felter: `sub, role, type, jti, iss, iat, exp` | Begrænser skaden hvis et token stjæles |
| Refresh token rotation | Nyt refresh token ved hver fornyelse; gamle `jti` markeres brugt i DB | Stjålne refresh tokens bliver hurtigt ugyldige |
| Reuse detection | Genbrug af et allerede brugt refresh token → **alle** brugerens sessioner lukkes | Opdager token-tyveri |
| Logout | `POST /auth/logout` tilbagekalder refresh token | Server-side sessionsafslutning |
| Rolleskift | Tilbagekalder brugerens refresh tokens | Gamle tokens med gammel rolle kan ikke fornyes |
| Token-type | `type`-claim tjekkes, så et refresh token ikke kan bruges som access token | Forhindrer token-forveksling |
| Algoritme låst | `jwt.decode(..., algorithms=["HS256"])` | Forhindrer `alg: none`-angreb |
| Timing-sikker login | Ved ukendt e-mail køres alligevel en bcrypt-verifikation | Forhindrer bruger-enumeration via svartid |
| Generisk fejlbesked | "Ugyldig e-mail eller adgangskode" i begge tilfælde | Afslører ikke om e-mailen findes |

## 2. Autorisation (hvad må du?)

**Rollebaseret (RBAC)** + **ejerskab**, håndhævet i to lag:

1. **API-laget** (`require_roles(...)`-dependency): grovkornet afvisning (403) før use casen kaldes.
2. **Applikationslaget** (`application/authorization.py`): finkornede regler som "en arrangør må kun
   ændre *egne* events" og "en kunde kan kun se *egne* bookinger". Reglerne gælder derfor uanset
   hvordan use casen kaldes.

| Handling | customer | organizer | admin |
|---|:-:|:-:|:-:|
| Se venues/events | ✔ | ✔ | ✔ |
| Booke, se/ændre/annullere egne bookinger | ✔ | ✔ | ✔ |
| Se/ændre andres bookinger | – | – | ✔ |
| Oprette venues | – | ✔ | ✔ |
| Oprette events | – | ✔ | ✔ |
| Ændre/slette events | – | egne | alle |
| Ændre/slette venues | – | – | ✔ |
| Se brugere, tildele roller | – | – | ✔ |

**Rollen læses altid fra databasen**, ikke fra tokenet. Et token der (forfalsket) påstår
`role: admin` giver derfor ingen ekstra rettigheder (`test_role_in_token_is_not_trusted_over_database`).

## 3. OWASP Top 10 (2021) – gennemgang

> OWASP udgav en ny version (Top 10:2025) i slutningen af 2025. Gennemgangen herunder følger
> 2021-udgaven, som er den mest udbredte reference; kategorierne overlapper i høj grad.
> Tjek hvilken udgave jeres undervisning forventer.

| # | Kategori | Risiko i løsningen | Tiltag | Test |
|---|---|---|---|---|
| A01 | **Broken Access Control** | Brugere tilgår andres bookinger (IDOR), privilegie-eskalering | RBAC + ejerskabstjek i use cases; 404 i stedet for 403 for andres bookinger (skjuler eksistens); rolle kan ikke sættes ved oprettelse (`extra="forbid"`); admin kan ikke fjerne egen admin-rolle | `tests/security/test_access_control.py` |
| A02 | **Cryptographic Failures** | Lækkede adgangskoder, svage tokens | bcrypt; `JWT_SECRET` min. 32 tegn, valideres ved opstart (fail fast); TLS via Azure ingress + HSTS i produktion; `sslmode=require` mod databasen | `test_passwords_are_stored_hashed_with_bcrypt`, `test_token_signed_with_wrong_secret_is_rejected` |
| A03 | **Injection** | SQL injection | Kun parametriserede forespørgsler (SQLAlchemy); stram typevalidering (Pydantic) af body, path og query | `test_sql_injection_payload_is_treated_as_plain_data` |
| A04 | **Insecure Design** | Oversalg, dobbeltbooking, misbrug af forretningslogik | Invarianter i domænet *og* som DB-constraints; rækkelåse mod race conditions; maks 10 billetter pr. booking; ikke-gætbare bookingnumre | `test_concurrency.py`, `test_booking_quantity_limits` |
| A05 | **Security Misconfiguration** | Stacktraces til klienten, manglende headers | Generisk 500-svar (detaljer kun i log); security headers (CSP, X-Frame-Options, nosniff, HSTS); CORS kun for konfigurerede origins; `Cache-Control: no-store` på `/auth` | `test_unhandled_errors_do_not_leak_internals`, `test_security_headers_are_present` |
| A06 | **Vulnerable & Outdated Components** | Kendte CVE'er i afhængigheder eller base image | `pip-audit` og `Grype` i CI (pipelinen fejler ved fund); Dependabot; låste versioner i `poetry.lock` | CI-job `security` og `build` |
| A07 | **Identification & Authentication Failures** | Brute force, svage adgangskoder, session-tyveri | Rate limiting på login (429); password-politik (8–72 bytes, ikke kun tal/bogstaver); korte access tokens; refresh-rotation og reuse detection | `test_login_is_rate_limited`, `test_weak_or_too_long_passwords_are_rejected`, `test_auth_use_cases.py` |
| A08 | **Software & Data Integrity Failures** | Manipuleret build/deploy | Signerede JWT'er; deploy via OIDC (ingen langlivede cloud-hemmeligheder); image bygges og scannes i CI før push; immutable image-tags (commit-SHA) | `test_unsigned_alg_none_token_is_rejected` |
| A09 | **Security Logging & Monitoring Failures** | Angreb opdages ikke | Struktureret request-log med request-id, statuskode og svartid; fejl logges server-side; logs samles i Azure Log Analytics | – |
| A10 | **Server-Side Request Forgery** | – | API'et laver ingen udgående requests baseret på brugerinput | ikke relevant |

## 4. Håndtering af hemmeligheder

- **Aldrig i kildekoden.** Al konfiguration læses fra miljøvariabler (`infrastructure/config.py`, 12-factor).
- **Lokalt:** `.env` (git-ignoreret). `.env.example` viser hvilke variabler der findes, uden værdier.
- **Docker:** `.env` er udelukket i `.dockerignore`, så hemmeligheder aldrig bages ind i imaget.
- **Kubernetes:** `Secret`-objekt, oprettet med `kubectl create secret` (eksempelfilen indeholder kun pladsholdere).
- **Azure:** Container Apps *secrets* (`secretref:`), krypteret i hvile. Hemmelighederne genereres tilfældigt af `infra/azure-setup.sh`.
- **CI/CD:** GitHub Actions logger ind i Azure med **OIDC** (kortlivet token pr. kørsel) – der ligger intet Azure-password i GitHub. Deploy kræver GitHub-environmentet `production`.
- **Fail fast:** API'et nægter at starte hvis `JWT_SECRET` mangler, er en kendt standardværdi eller er kortere end 32 tegn.

## 5. Container-sikkerhed

- Multi-stage build: compiler, Poetry og pip-cache er ikke med i det endelige image.
- Kører som ikke-root bruger (`uid 10001`); koden ejes af root og kan ikke ændres af processen.
- Kubernetes: `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, alle Linux capabilities fjernet, seccomp `RuntimeDefault`.
- Imaget scannes for sårbarheder (Grype) i CI før det pushes.

## 6. Kendte begrænsninger

- Rate limiteren er pr. instans (in-memory). Med flere replikaer kan en angriber få `replikaer × 5` forsøg pr. minut. Løsning: delt tæller i Redis eller rate limiting i en API-gateway/Azure Front Door.
- HS256 bruger én delt nøgle. Hvis andre tjenester skal verificere tokens, er RS256/ES256 (offentlig/privat nøgle) bedre.
- Ingen kontolåsning efter gentagne fejl, ingen 2-faktor-login og ingen e-mail-verifikation.
- Ingen audit-log over administrative handlinger (fx rolleskift) ud over request-loggen.
