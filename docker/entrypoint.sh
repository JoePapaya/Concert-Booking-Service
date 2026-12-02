#!/bin/sh
# Kører databasemigrationer før API'et starter. Sæt RUN_MIGRATIONS=false hvis
# migrationer i stedet køres som et separat job (fx Kubernetes Job).
# Migrationer er beskyttet af en PostgreSQL advisory lock (se alembic/env.py), så flere
# replikaer der starter samtidig ikke migrerer oven i hinanden.
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "Kører databasemigrationer..."
    alembic upgrade head
fi

exec "$@"
