"""Oversætter exceptions fra de indre lag til HTTP-svar ét centralt sted.

Use cases og domæne kender intet til HTTP; de kaster blot meningsfulde exceptions.
Rækkefølgen i `_STATUS_MAP` betyder noget: første match i klassehierarkiet vinder.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from application.exceptions import AuthenticationError, AuthorizationError, InvalidTokenError
from domain.exceptions import ConflictError, DomainError, DomainValidationError, NotFoundError
from infrastructure.exceptions import DatabaseUnavailableError, PersistenceConflictError

logger = logging.getLogger("api.errors")

_STATUS_MAP: list[tuple[type[Exception], int]] = [
    (NotFoundError, 404),
    (ConflictError, 409),
    (DomainValidationError, 422),
    (DomainError, 400),
    (AuthenticationError, 401),
    (InvalidTokenError, 401),
    (AuthorizationError, 403),
    (PersistenceConflictError, 409),
    (DatabaseUnavailableError, 503),
]


def _error_response(status_code: int, exc: Exception, headers: dict | None = None):
    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc), "error": type(exc).__name__},
        headers=headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    for exc_type, status_code in _STATUS_MAP:

        async def handler(request: Request, exc: Exception, _status: int = status_code):
            headers = {"WWW-Authenticate": "Bearer"} if _status == 401 else None
            if _status >= 500:
                logger.error("Infrastrukturfejl på %s: %s", request.url.path, exc)
            return _error_response(_status, exc, headers)

        app.add_exception_handler(exc_type, handler)

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        # Log hele fejlen server-side, men lad aldrig stacktraces/interne detaljer
        # slippe ud til klienten (OWASP A05 Security Misconfiguration).
        logger.exception("Uventet fejl på %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Der opstod en intern fejl", "error": "InternalServerError"},
        )
