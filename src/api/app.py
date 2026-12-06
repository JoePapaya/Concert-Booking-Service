import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.container import Container, build_production_container
from api.error_handlers import register_error_handlers
from api.middleware import RequestLoggingMiddleware, SecurityHeadersMiddleware
from api.routers import auth, bookings, events, health, users, venues
from application.use_cases.user import EnsureAdminUseCase
from infrastructure.exceptions import PersistenceConflictError

logger = logging.getLogger("api")

DESCRIPTION = """
Cloudbaseret event booking-service.

**Roller:** `customer` (booker billetter), `organizer` (opretter venues/events),
`admin` (alt, inkl. rolletildeling).

Log ind via **Authorize** (brugernavn = e-mail) for at kalde beskyttede endpoints.
"""


def _bootstrap_admin(container: Container) -> None:
    s = container.settings
    if s.admin_email and s.admin_password:
        try:
            EnsureAdminUseCase(container.uow_factory(), container.password_hasher).execute(
                s.admin_name, s.admin_email, s.admin_password
            )
        except PersistenceConflictError:
            # Flere replikaer startede samtidig, og en anden nåede at oprette admin først.
            logger.info("Admin-bruger blev oprettet af en anden instans")
            return
        logger.info("Admin-bruger sikret: %s", s.admin_email)


def create_app(container: Container | None = None) -> FastAPI:
    """Application factory. Tests kan injicere en container med in-memory repositories."""
    container = container or build_production_container()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        _bootstrap_admin(container)
        yield

    app = FastAPI(
        title="Concert Booking Service",
        version="1.0.0",
        description=DESCRIPTION,
        lifespan=lifespan,
    )
    app.state.container = container

    app.add_middleware(SecurityHeadersMiddleware, enable_hsts=container.settings.is_production)
    app.add_middleware(RequestLoggingMiddleware)
    if container.settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=container.settings.cors_origins,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type"],
        )

    register_error_handlers(app)
    for router in (
        health.router,
        auth.router,
        users.router,
        venues.router,
        events.router,
        bookings.router,
    ):
        app.include_router(router)
    return app
