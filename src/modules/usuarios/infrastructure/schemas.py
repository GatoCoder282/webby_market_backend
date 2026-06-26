"""Schemas Pydantic del módulo usuarios (capa infrastructure).

Validan/serializan request y response en el borde HTTP. No se usa EmailStr para
evitar la dependencia email-validator; el formato de email lo valida el VO Email
del dominio.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    tenant_slug: str = Field(examples=["piel-radiante-bo"])
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    must_change_password: bool = False


class RefreshRequest(BaseModel):
    tenant_slug: str
    refresh_token: str


class CambiarPasswordRequest(BaseModel):
    password_actual: str
    password_nuevo: str


class ForgotPasswordRequest(BaseModel):
    tenant_slug: str = Field(examples=["piel-radiante-bo"])
    email: str


class ResetPasswordRequest(BaseModel):
    tenant_slug: str
    token: str
    password_nuevo: str


class CrearUsuarioRequest(BaseModel):
    email: str
    password: str
    nombre: str
    apellido: str | None = None
    rol_nombre: str = "vendedor"


class AsignarRolesRequest(BaseModel):
    """Reemplaza los roles del usuario. Normalmente uno (ej: ['vendedor'])."""

    roles: list[str] = Field(min_length=1, examples=[["vendedor"]])


class UsuarioResponse(BaseModel):
    id: UUID
    email: str
    nombre: str
    apellido: str | None
    activo: bool
    must_change_password: bool
    roles: list[str]


class MeResponse(BaseModel):
    usuario_id: UUID
    tenant_id: UUID
    roles: list[str]
