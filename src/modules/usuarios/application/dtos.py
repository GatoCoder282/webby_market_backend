"""DTOs del módulo usuarios (capa application)."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class LoginResult:
    access_token: str
    refresh_token: str
    usuario_id: UUID
    must_change_password: bool


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class UsuarioDTO:
    id: UUID
    email: str
    nombre: str
    apellido: str | None
    activo: bool
    must_change_password: bool
    roles: tuple[str, ...]
