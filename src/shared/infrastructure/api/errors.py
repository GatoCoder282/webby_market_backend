"""Traducción de errores de dominio a HTTP (capa infrastructure).

El dominio/aplicación lanzan DomainError (agnósticos de transporte). Aquí, en el
borde HTTP, se mapean a códigos de estado.

Forma de error UNIFICADA (Parte 3, A4) para TODOS los handlers:
    {"detail": {"code": "<codigo>", "message": "<mensaje legible>"}}
Los errores de validación de entrada (422) agregan además "errors" con el detalle
campo a campo de Pydantic.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.shared.domain.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    DomainError,
    NotFoundError,
    StorageError,
    ValidationError,
)

logger = logging.getLogger("webby.errors")

_STATUS_MAP: list[tuple[type[DomainError], int]] = [
    (ValidationError, 422),
    (NotFoundError, 404),
    (ConflictError, 409),
    (AuthenticationError, 401),
    (AuthorizationError, 403),
    (StorageError, 502),
]


def _status_for(exc: DomainError) -> int:
    for exc_type, status_code in _STATUS_MAP:
        if isinstance(exc, exc_type):
            return status_code
    return 400


def _body(code: str, message: str, **extra: object) -> dict:
    return {"detail": {"code": code, "message": message, **extra}}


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
            content=_body(exc.code, exc.message),
            headers=headers,
        )

    @app.exception_handler(IntegrityError)
    async def _handle_integrity_error(_: Request, exc: IntegrityError) -> JSONResponse:
        # Red de seguridad: una violación de integridad de la DB (FK inexistente,
        # valor duplicado, etc.) que no se validó antes → 409 limpio, no un 500.
        logger.warning("IntegrityError no anticipado: %s", exc.orig)
        return JSONResponse(
            status_code=409,
            content=_body(
                "integrity_error",
                "La operación viola una restricción de integridad "
                "(referencia inexistente o valor duplicado).",
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_body(
                "validation_error",
                "Los datos de entrada no son válidos.",
                errors=jsonable_encoder(exc.errors()),
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(
        _: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        # Normaliza cualquier HTTPException (las nuestras pasan un dict con code;
        # las del framework, p.ej. 404 de ruta, pasan un string) a la forma única.
        detail = exc.detail
        if isinstance(detail, dict) and "code" in detail and "message" in detail:
            content = {"detail": detail}
        else:
            content = _body("http_error", str(detail))
        return JSONResponse(
            status_code=exc.status_code, content=content, headers=exc.headers
        )
