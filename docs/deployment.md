# Deployment, CI/CD og drift

## 1. Miljøer

| Miljø | Hvordan | Database |
|---|---|---|
| Lokal udvikling | `docker compose up --build` | PostgreSQL-container |
| CI | GitHub Actions (service container, docker compose, kind) | PostgreSQL-container |
| Kubernetes (lokal/CI) | `kubectl apply -k k8s` i kind/minikube/Docker Desktop | PostgreSQL StatefulSet |
| Produktion | Azure Container Apps | Azure Database for PostgreSQL – Flexible Server |

Det **samme image** bruges i alle miljøer; kun miljøvariablerne er forskellige (12-factor).

## 2. Docker

**Multi-stage build** (`Dockerfile`):

1. `builder`: installerer Poetry og kun runtime-afhængighederne (`--only main`) i `/opt/venv`.
2. `runtime`: kopierer `/opt/venv` + kildekode over i et rent `python:3.14-slim`. Poetry, pip-cache
   og dev-afhængigheder (pytest, ruff …) er ikke med → mindre image (≈ 260 MB) og mindre angrebsflade.

Ved opstart kører `docker/entrypoint.sh` `alembic upgrade head` (kan slås fra med
`RUN_MIGRATIONS=false`) og starter derefter uvicorn. Migrationer er beskyttet af en PostgreSQL
*advisory lock*, så flere replikaer der starter samtidig ikke migrerer oven i hinanden.

```bash
docker build -t concert-booking-service:local .
docker compose up --build          # API + DB, læser .env
docker compose logs -f api
docker compose down                # stop (data bevares i volumen pgdata)
docker compose down -v             # stop og slet data
```

## 3. Kubernetes

Manifests i `k8s/` (kustomize):

| Fil | Ressource | Bemærkning |
|---|---|---|
| `namespace.yaml` | Namespace | `concert-booking` |
| `configmap.yaml` | ConfigMap | Ikke-hemmelig konfiguration |
| `secret.example.yaml` | Secret (eksempel) | Oprettes med `kubectl create secret` – ikke i git |
| `postgres.yaml` | StatefulSet + headless Service + PVC | Kun til lokal test; i cloud bruges managed DB |
| `migration-job.yaml` | Job | Kører migrationer én gang i stedet for i hver pod |
| `api-deployment.yaml` | Deployment + Service + HorizontalPodAutoscaler | 2–5 replikaer, rolling update uden nedetid, probes |

```bash
# Fx med kind:  kind create cluster && kind load docker-image concert-booking-service:local
kubectl apply -f k8s/namespace.yaml
kubectl -n concert-booking create secret generic concert-api-secrets \
  --from-literal=POSTGRES_PASSWORD=<pw> \
  --from-literal=DATABASE_URL='postgresql+psycopg://postgres:<pw>@postgres:5432/concert_booking_db' \
  --from-literal=JWT_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')" \
  --from-literal=ADMIN_EMAIL=admin@example.com --from-literal=ADMIN_PASSWORD=<pw>
kubectl apply -k k8s
kubectl -n concert-booking rollout status deployment/concert-api
kubectl -n concert-booking port-forward svc/concert-api 8080:80   # -> http://localhost:8080/docs
```

CI-jobbet `k8s` gør præcis dette i en kind-klynge ved hvert push, så manifestene er testet.

**Probes:** *readiness* (`/health/ready`) tjekker databasen – en pod får først trafik når den kan
betjene den. *liveness* (`/health`) tjekker kun processen – så en database-nedetid ikke får
Kubernetes til at genstarte alle pods unødigt.

## 4. Azure (produktion)

```mermaid
flowchart LR
    Dev[Udvikler] -->|git push main| GH[GitHub Actions]
    GH -->|docker push| GHCR[(GitHub Container<br/>Registry)]
    GH -->|OIDC login +<br/>az containerapp update| ACA
    subgraph Azure["Azure (resource group rg-concert-booking)"]
        ACA[Container Apps<br/>concert-api<br/>1-3 replikaer, HTTPS]
        PG[(Azure Database for<br/>PostgreSQL Flexible)]
        LA[Log Analytics]
        ACA -->|TLS, sslmode=require| PG
        ACA -.logs.-> LA
    end
    GHCR -->|pull image| ACA
    User[Klient] -->|HTTPS| ACA
```

### Hvorfor Azure Container Apps?
- Kører containeren direkte (samme image som lokalt) – serverless, ingen VM'er at vedligeholde.
- Managed HTTPS-ingress med certifikat, autoskalering (HTTP-baseret scale rule, 1–3 replikaer).
- Revisions: hver deploy giver en ny revision, og der kan rulles tilbage til en tidligere.
- Bygget på Kubernetes, men uden at man selv skal drive en klynge (AKS ville være overkill her).

### Opsætning (engangs)

1. **Push til `main`** – pipelinen bygger og pusher imaget til GHCR (deploy-jobbet springes over indtil videre).
2. **Gør pakken tilgængelig:** GitHub → *Packages* → `concert-booking-service` → *Package settings* →
   *Change visibility* → Public. (Alternativt: sæt `GHCR_PAT` til et token med `read:packages`.)
3. **Opret Azure-ressourcerne** (kræver Azure CLI og `az login`):
   ```bash
   GITHUB_REPO=JoePapaya/Concert-Booking-Service ./infra/azure-setup.sh
   ```
   Scriptet opretter resource group, PostgreSQL, Container Apps-miljø, selve appen og en
   OIDC-app-registrering, og udskriver de værdier der skal ind i GitHub.
4. **I GitHub** (Settings → Secrets and variables → Actions): tilføj de udskrevne *secrets*
   (`AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`) og *variables*
   (`AZURE_CONTAINER_APP`, `AZURE_RESOURCE_GROUP`, `AZURE_APP_URL`).
   Opret environment'et **production** (Settings → Environments) – her kan man evt. kræve
   manuel godkendelse før deploy.
5. Kør pipelinen igen (push eller *Run workflow*). Nu deployes og røgtestes produktion automatisk.

**Omkostninger:** PostgreSQL Burstable B1ms er den største post (få hundrede kr./md.). Container
Apps har et gratis månedligt forbrug. Med "Azure for Students" dækkes det af kreditten.
Slet alt når projektet er afleveret: `az group delete --name rg-concert-booking --yes`.

## 5. CI/CD-pipeline

`.github/workflows/ci-cd.yml`:

```mermaid
flowchart LR
    L[lint<br/>ruff] --> T[test<br/>pytest + Postgres<br/>coverage ≥ 85 %]
    L --> S[security<br/>pip-audit + bandit]
    T --> B[build<br/>docker build<br/>Grype scan<br/>E2E mod compose]
    S --> B
    B --> K[k8s<br/>kind deploy<br/>+ røgtest]
    K --> P[publish<br/>push til GHCR<br/>kun main]
    P --> D[deploy<br/>Azure Container Apps<br/>+ røgtest af prod]
```

| Job | Kører på | Fejler hvis |
|---|---|---|
| lint | alle push/PR | stil- eller lint-fejl (ruff) |
| test | alle push/PR | en test fejler eller coverage < 85 % |
| security | alle push/PR | kendt CVE i en afhængighed (pip-audit) eller usikkert kodemønster (bandit) |
| build | alle push/PR | image kan ikke bygges, kritisk *fixable* sårbarhed i imaget (Grype), eller E2E fejler |
| k8s | alle push/PR | udrulning i kind eller readiness-tjek fejler |
| publish | kun push til `main` | – |
| deploy | kun `main` og når Azure er sat op | udrulning eller røgtest af produktion fejler |

**DevSecOps:** sikkerhed er en fast del af pipelinen – *SCA* (dependency-scanning: pip-audit),
*SAST* (statisk kodeanalyse: bandit + ruffs `S`-regler), *container-scanning* (Grype) og
Dependabot til automatiske opdaterings-PR'er. Image-tags er commit-SHA'en, så det altid er
sporbart hvilken kode der kører i produktion, og en rollback er blot at deploye en ældre SHA.

## 6. Distribuerede systemer: skalering og statelessness

**API'et er stateless:** ingen sessionsdata i hukommelsen – login er JWT, og al tilstand ligger i
PostgreSQL. Derfor kan der køres et vilkårligt antal replikaer bag load balanceren, og en
request kan ramme en hvilken som helst instans.

**Undtagelse:** rate limiterens tællere ligger i hukommelsen pr. instans (se `docs/security.md`).

**Database-forbindelser:** hver replika har sin egen connection pool (`DB_POOL_SIZE` +
`DB_MAX_OVERFLOW`). Det samlede antal forbindelser er altså

```
replikaer × (pool_size + max_overflow)  ≤  PostgreSQL max_connections
```

Med 3 replikaer × (5 + 5) = 30 forbindelser er vi langt under B1ms-grænsen. Skal der skaleres
mere, er næste skridt en connection pooler (PgBouncer, som Azure Flexible Server har indbygget).
`pool_pre_ping` sikrer at døde forbindelser (fx efter en database-failover) opdages og genåbnes.

**Konsistens ved samtidighed:** fordi flere replikaer kan behandle bookinger til samme event
samtidig, kan konsistensen ikke sikres i applikationens hukommelse (fx med en Python-lås). Den
sikres i stedet i databasen med rækkelåse og constraints – det eneste sted alle replikaer deler.

**Migrationer ved flere replikaer:** beskyttet af en advisory lock (Docker/Azure) eller kørt som
et separat Job (Kubernetes).
