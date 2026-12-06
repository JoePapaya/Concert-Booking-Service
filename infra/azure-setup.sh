#!/usr/bin/env bash
# Engangsopsætning af Azure-miljøet til Concert Booking Service.
#
# Opretter:
#   * Resource group
#   * Azure Database for PostgreSQL - Flexible Server (Burstable B1ms, billigste tier)
#   * Log Analytics workspace + Container Apps environment
#   * Container App (API'et) med secrets, health probes og autoskalering 1-3 replikaer
#   * En Entra ID app-registrering med OIDC "federated credential", så GitHub Actions
#     kan deploye UDEN at gemme et Azure-password i GitHub
#
# Forudsætninger:
#   * Azure CLI (`az login` udført) og en subscription (fx "Azure for Students")
#   * Imaget er pushet til GHCR mindst én gang (push til main kører pipelinen)
#   * GHCR-pakken er gjort offentlig, ELLER GHCR_PAT er sat (PAT med read:packages)
#
# Brug (Git Bash / WSL / Cloud Shell):
#   GITHUB_REPO=JoePapaya/Concert-Booking-Service ./infra/azure-setup.sh
set -euo pipefail

# ---------- Konfiguration (kan overskrives med miljøvariabler) ----------
LOCATION="${LOCATION:-northeurope}"
RG="${RG:-rg-concert-booking}"
SUFFIX="${SUFFIX:-$(openssl rand -hex 3)}"
PG_SERVER="${PG_SERVER:-pg-concert-${SUFFIX}}"
PG_ADMIN="${PG_ADMIN:-concertadmin}"
PG_DB="${PG_DB:-concert_booking_db}"
ENV_NAME="${ENV_NAME:-cae-concert-booking}"
APP_NAME="${APP_NAME:-concert-api}"
GITHUB_REPO="${GITHUB_REPO:?Sæt GITHUB_REPO, fx JoePapaya/Concert-Booking-Service}"
IMAGE="${IMAGE:-ghcr.io/$(echo "${GITHUB_REPO%%/*}" | tr '[:upper:]' '[:lower:]')/concert-booking-service:latest}"
ADMIN_EMAIL="${ADMIN_EMAIL:-admin@example.com}"

# Hemmeligheder genereres tilfældigt og vises KUN i terminalen til sidst.
PG_PASSWORD="${PG_PASSWORD:-$(openssl rand -base64 24 | tr -d '/+=')Aa1!}"
JWT_SECRET="${JWT_SECRET:-$(openssl rand -base64 64 | tr -d '\n/+=')}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-$(openssl rand -base64 18 | tr -d '/+=')Aa1}"

SUBSCRIPTION_ID="$(az account show --query id -o tsv)"
TENANT_ID="$(az account show --query tenantId -o tsv)"

echo ">> Registrerer resource providers"
az provider register --namespace Microsoft.App --wait
az provider register --namespace Microsoft.OperationalInsights --wait
az provider register --namespace Microsoft.DBforPostgreSQL --wait
az extension add --name containerapp --upgrade --only-show-errors

echo ">> Resource group: $RG ($LOCATION)"
az group create --name "$RG" --location "$LOCATION" -o none

if az postgres flexible-server show --resource-group "$RG" --name "$PG_SERVER" -o none 2>/dev/null; then
  # Genkørsel: serveren findes allerede -> sæt et nyt (kendt) admin-password i stedet.
  echo ">> PostgreSQL Flexible Server findes allerede: $PG_SERVER (sætter nyt admin-password)"
  az postgres flexible-server update \
    --resource-group "$RG" --name "$PG_SERVER" --admin-password "$PG_PASSWORD" -o none
else
  echo ">> PostgreSQL Flexible Server: $PG_SERVER (tager 5-10 min)"
  az postgres flexible-server create \
    --resource-group "$RG" --name "$PG_SERVER" --location "$LOCATION" \
    --tier Burstable --sku-name Standard_B1ms --storage-size 32 --version 17 \
    --admin-user "$PG_ADMIN" --admin-password "$PG_PASSWORD" \
    --public-access 0.0.0.0 \
    --yes -o none
  # --public-access 0.0.0.0 = tillad kun forbindelser fra Azure-tjenester (ikke internettet).
fi
# Nyere Azure CLI: databasens navn angives med --name (tidligere --database-name).
if [[ -z "$(az postgres flexible-server db list --resource-group "$RG" --server-name "$PG_SERVER" \
     --query "[?name=='${PG_DB}'].name" -o tsv)" ]]; then
  az postgres flexible-server db create \
    --resource-group "$RG" --server-name "$PG_SERVER" --name "$PG_DB" -o none
fi

DATABASE_URL="postgresql+psycopg://${PG_ADMIN}:${PG_PASSWORD}@${PG_SERVER}.postgres.database.azure.com:5432/${PG_DB}?sslmode=require"

echo ">> Container Apps environment: $ENV_NAME"
az containerapp env create \
  --name "$ENV_NAME" --resource-group "$RG" --location "$LOCATION" -o none

REGISTRY_ARGS=()
if [[ -n "${GHCR_PAT:-}" ]]; then
  REGISTRY_ARGS=(--registry-server ghcr.io --registry-username "${GITHUB_REPO%%/*}"
                 --registry-password "$GHCR_PAT")
fi

echo ">> Container App: $APP_NAME ($IMAGE)"
az containerapp create \
  --name "$APP_NAME" --resource-group "$RG" --environment "$ENV_NAME" \
  --image "$IMAGE" "${REGISTRY_ARGS[@]}" \
  --target-port 8000 --ingress external \
  --min-replicas 1 --max-replicas 3 \
  --cpu 0.5 --memory 1.0Gi \
  --secrets "database-url=${DATABASE_URL}" "jwt-secret=${JWT_SECRET}" \
            "admin-password=${ADMIN_PASSWORD}" \
  --env-vars "DATABASE_URL=secretref:database-url" "JWT_SECRET=secretref:jwt-secret" \
             "ADMIN_PASSWORD=secretref:admin-password" "ADMIN_EMAIL=${ADMIN_EMAIL}" \
             "ENVIRONMENT=production" "PRICING_STRATEGY=early_bird" \
             "DB_POOL_SIZE=5" "DB_MAX_OVERFLOW=5" \
  --scale-rule-name http-rule --scale-rule-type http --scale-rule-http-concurrency 50 \
  -o none

APP_URL="https://$(az containerapp show -n "$APP_NAME" -g "$RG" --query properties.configuration.ingress.fqdn -o tsv)"

echo ">> OIDC: app-registrering til GitHub Actions"
APP_ID="$(az ad app create --display-name "gh-${APP_NAME}-deployer" --query appId -o tsv)"
az ad sp create --id "$APP_ID" -o none || true
az ad app federated-credential create --id "$APP_ID" --parameters "{
  \"name\": \"github-production\",
  \"issuer\": \"https://token.actions.githubusercontent.com\",
  \"subject\": \"repo:${GITHUB_REPO}:environment:production\",
  \"audiences\": [\"api://AzureADTokenExchange\"]
}" -o none
# Nyere GitHub-repos sender et subject med uforanderlige id'er:
#   repo:<ejer>@<ejer-id>/<repo>@<repo-id>:environment:production
# Vi tilføjer derfor også en credential med det format (id'erne hentes fra GitHubs API).
GH_IDS="$(curl -fsS "https://api.github.com/repos/${GITHUB_REPO}" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["owner"]["id"], d["id"])' || true)"
if [[ -n "$GH_IDS" ]]; then
  read -r GH_OWNER_ID GH_REPO_ID <<< "$GH_IDS"
  az ad app federated-credential create --id "$APP_ID" --parameters "{
    \"name\": \"github-production-ids\",
    \"issuer\": \"https://token.actions.githubusercontent.com\",
    \"subject\": \"repo:${GITHUB_REPO%%/*}@${GH_OWNER_ID}/${GITHUB_REPO##*/}@${GH_REPO_ID}:environment:production\",
    \"audiences\": [\"api://AzureADTokenExchange\"]
  }" -o none
fi
# Mindste privilegium: kun adgang til denne resource group.
az role assignment create --assignee "$APP_ID" --role Contributor \
  --scope "/subscriptions/${SUBSCRIPTION_ID}/resourceGroups/${RG}" -o none

cat <<EOF

=====================================================================
 Færdig!  API: ${APP_URL}/docs
=====================================================================
 Tilføj i GitHub -> Settings -> Secrets and variables -> Actions:

   Secrets:
     AZURE_CLIENT_ID        = ${APP_ID}
     AZURE_TENANT_ID        = ${TENANT_ID}
     AZURE_SUBSCRIPTION_ID  = ${SUBSCRIPTION_ID}

   Variables:
     AZURE_CONTAINER_APP    = ${APP_NAME}
     AZURE_RESOURCE_GROUP   = ${RG}
     AZURE_APP_URL          = ${APP_URL}

 Opret også et environment ved navn "production" (Settings -> Environments).

 Gem disse et sikkert sted (vises kun nu):
   Admin login:        ${ADMIN_EMAIL} / ${ADMIN_PASSWORD}
   PostgreSQL:         ${PG_ADMIN} / ${PG_PASSWORD}  (${PG_SERVER})

 Slet ALT igen (stopper alle omkostninger):
   az group delete --name ${RG} --yes --no-wait
=====================================================================
EOF
