"""Traducción de errores de dominio a HTTP (capa infrastructure).

El dominio/aplicación lanzan DomainError (agnósticos de transporte). Aquí, en el
borde HTTP, se mapean a códigos de estado. Así el dominio no conoce FastAPI.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from src.shared.domain.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    DomainError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger("webby.errors")

_STATUS_MAP: list[tuple[type[DomainError], int]] = [
    (ValidationError, 422),
    (NotFoundError, 404),
    (ConflictError, 409),
    (AuthenticationError, 401),
    (AuthorizationError, 403),
]


def _status_for(exc: DomainError) -> int:
    for exc_type, status_code in _STATUS_MAP:
        if isinstance(exc, exc_type):
            return status_code
    return 400


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _handle_domain_error(_: Request, exc: DomainError) -> JSONResponse:
        status_code = _status_for(exc)
        if status_code >= 500:
            logger.exception("Error de dominio no controlado", exc_info=exc)
        headers = (
            {"WWW-Authenticate": "Bearer"}
            if isinstance(exc, AuthenticationError)
            else None
        )
        return JSONResponse(
            status_code=status_code,
            content={"error": exc.code, "detail": exc.message},
            headers=headers,
        )

    @app.exception_handler(IntegrityError)
    async def _handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        # Red de seguridad: una violación de integridad de la DB (FK inexistente,
        # valor duplicado, etc.) que no se validó antes → 409 limpio, no un 500.
        logger.warning("IntegrityError no anticipado: %s", exc.orig)
        return JSONResponse(
            status_code=409,
            content={
                "error": "integrity_error",
                "detail": "La operación viola una restricción de integridad "
                "(referencia inexistente o valor duplicado).",
            },
        )
