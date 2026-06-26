"""Modelos SQLAlchemy del módulo organizacion (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import Boolean, String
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


class SucursalModel(UUIDPKMixin, TenantMixin, AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = "sucursales"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    direccion: Mapped[str | None] = mapped_column(String, nullable=True)
    ciudad: Mapped[str | None] = mapped_column(String, nullable=True)
    telefono: Mapped[str | None] = mapped_column(String, nullable=True)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    es_principal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    configuracion: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class AlmacenModel(UUIDPKMixin, TenantMixin, AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = "almacenes"

    sucursal_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
