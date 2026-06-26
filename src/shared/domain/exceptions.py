"""Excepciones del dominio (capa domain, pura).

Errores de negocio agnósticos de transporte. La capa de infraestructura
(api/errors.py) los traduce a códigos HTTP. Nunca lanzar HTTPException aquí.
"""

from __future__ import annotations


class DomainError(Exception):
    """Error base del dominio."""

    code: str = "domain_error"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.__doc__ or self.code)
        self.message = message or (self.__doc__ or self.code)


class ValidationError(DomainError):
    """Datos inválidos según las reglas del dominio."""

    code = "validation_error"


class NotFoundError(DomainError):
    """El recurso solicitado no existe (en el tenant actual)."""

    code = "not_found"


class ConflictError(DomainError):
    """Conflicto con el estado actual (p.ej. valor único duplicado)."""

    code = "conflict"


class AuthenticationError(DomainError):
    """Credenciales inválidas o sesión no válida."""

    code = "authentication_error"


class AuthorizationError(DomainError):
    """El usuario no tiene permisos para esta acción."""

    code = "authorization_error"


class StorageError(DomainError):
    """Fallo al subir/eliminar un archivo en el almacenamiento externo (Cloudinary)."""

    code = "storage_error"
