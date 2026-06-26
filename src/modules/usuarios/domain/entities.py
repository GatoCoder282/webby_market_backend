"""Entidades del módulo usuarios / acceso (capa domain, pura).

Incluye el sub-dominio de acceso: Usuario (staff), Rol, UsuarioRol y Sesion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.shared.domain.entity import Entity

ROLES_SISTEMA = ("admin", "vendedor")


@dataclass(eq=False, kw_only=True)
class Usuario(Entity):
    tenant_id: UUID
    email: str  # normalizado (lowercase)
    password_hash: str
    nombre: str
    apellido: str | None = None
    activo: bool = True
    must_change_password: bool = False
    ultimo_login: datetime | None = None
    creado_por: UUID | None = None
    creado_en: datetime | None = None

    def registrar_login(self, when: datetime) -> None:
        self.ultimo_login = when

    def desactivar(self) -> None:
        self.activo = False

    def cambiar_password(self, nuevo_hash: str) -> None:
        self.password_hash = nuevo_hash
        self.must_change_password = False


@dataclass(eq=False, kw_only=True)
class Rol(Entity):
    tenant_id: UUID
    nombre: str  # admin | vendedor | ...
    es_sistema: bool = False
    permisos: dict = field(default_factory=dict)


@dataclass(eq=False, kw_only=True)
class UsuarioRol(Entity):
    tenant_id: UUID
    usuario_id: UUID
    rol_id: UUID
    sucursal_id: UUID | None = None


@dataclass(eq=False, kw_only=True)
class Sesion(Entity):
    tenant_id: UUID
    usuario_id: UUID
    refresh_token_hash: str
    expira_en: datetime
    ip: str | None = None
    user_agent: str | None = None
    revocado: bool = False
    creado_en: datetime | None = None

    def revocar(self) -> None:
        self.revocado = True

    def esta_vigente(self, ahora: datetime) -> bool:
        return not self.revocado and self.expira_en > ahora


@dataclass(eq=False, kw_only=True)
class PasswordResetToken(Entity):
    """Token de recuperación de contraseña del staff (se guarda hasheado)."""

    tenant_id: UUID
    usuario_id: UUID
    token_hash: str
    expira_en: datetime
    usado: bool = False

    def es_valido(self, ahora: datetime) -> bool:
        return not self.usado and self.expira_en > ahora
