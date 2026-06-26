"""Modelos SQLAlchemy del módulo ecommerce (capa infrastructure).

`cuentas_clientes_web` y `tokens_cuenta_web` son GLOBALES: sin tenant_id ni RLS.
`carritos` es tenant-scoped (RLS).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    AuditMixin,
    Base,
    TenantMixin,
    TimestampMixin,
    UUIDPKMixin,
)


class CuentaClienteWebModel(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "cuentas_clientes_web"

    email: Mapped[str] = mapped_column(String, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    verificado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    nombre: Mapped[str | None] = mapped_column(String, nullable=True)
    telefono: Mapped[str | None] = mapped_column(String, nullable=True)
    ultimo_login: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    proveedor_oauth: Mapped[str | None] = mapped_column(String, nullable=True)
    oauth_id: Mapped[str | None] = mapped_column(String, nullable=True)
    tipo_declarado: Mapped[str | None] = mapped_column(String, nullable=True)
    datos_profesionales: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        UniqueConstraint("email", name="uq_cuentas_clientes_web_email"),
    )


class TokenCuentaWebModel(UUIDPKMixin, Base):
    __tablename__ = "tokens_cuenta_web"

    cuenta_cliente_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False
    )
    proposito: Mapped[str] = mapped_column(String, nullable=False)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, index=True)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usado: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CarritoModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "carritos"

    cuenta_cliente_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    session_id: Mapped[str | None] = mapped_column(String, nullable=True)
    items: Mapped[list] = mapped_column(JSONB, nullable=False, server_default="[]")
