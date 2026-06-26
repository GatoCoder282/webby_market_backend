"""Modelos SQLAlchemy del módulo usuarios / acceso (capa infrastructure).

Todas las tablas son tenant-scoped (tenant_id + RLS). Índices únicos COMPUESTOS
con tenant_id (p.ej. (tenant_id, email)).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    AuditMixin,
    Base,
    SoftDeleteMixin,
    TenantMixin,
    UUIDPKMixin,
)


class UsuarioModel(UUIDPKMixin, TenantMixin, AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = "usuarios"

    email: Mapped[str] = mapped_column(String, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    apellido: Mapped[str | None] = mapped_column(String, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    ultimo_login: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_usuarios_tenant_email"),
    )


class RolModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "roles"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    es_sistema: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    permisos: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")

    __table_args__ = (
        UniqueConstraint("tenant_id", "nombre", name="uq_roles_tenant_nombre"),
    )


class UsuarioRolModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "usuario_roles"

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rol_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    sucursal_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)


class SesionModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "sesiones"

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    refresh_token_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    ip: Mapped[str | None] = mapped_column(String, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String, nullable=True)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revocado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )


class PasswordResetTokenModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "password_reset_tokens"

    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usado: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
