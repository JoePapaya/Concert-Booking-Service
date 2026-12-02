# syntax=docker/dockerfile:1
#
# Multi-stage build:
#   1) builder: installerer Poetry og afhængigheder i et isoleret virtualenv
#   2) runtime: kopierer KUN virtualenv + kildekode. Poetry, pip-cache og build-værktøjer
#      kommer ikke med i det endelige image -> mindre image og mindre angrebsflade.

ARG PYTHON_VERSION=3.14

# ---------- Stage 1: builder ----------
FROM python:${PYTHON_VERSION}-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN pip install "poetry==2.5.1" && python -m venv /opt/venv

WORKDIR /build
# Kopiér kun dependency-filerne først, så Docker-laget caches indtil de ændres.
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root


# ---------- Stage 2: runtime ----------
FROM python:${PYTHON_VERSION}-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PATH="/opt/venv/bin:$PATH"

# Kør aldrig som root i containeren (princippet om mindste privilegium).
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin app

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
# Koden ejes af root og er kun læsbar for app-brugeren -> kan ikke ændres ved et indbrud.
COPY main.py alembic.ini ./
COPY alembic ./alembic
COPY src ./src
COPY --chmod=755 docker/entrypoint.sh /entrypoint.sh

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

ENTRYPOINT ["/entrypoint.sh"]
# --proxy-headers: læs klientens rigtige IP fra X-Forwarded-For bag cloud-ingress
# (bruges af login rate limiteren).
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
