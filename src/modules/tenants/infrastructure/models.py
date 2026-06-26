"""Modelos SQLAlchemy del módulo tenants (capa infrastructure).

`tenants` es el registro raíz: NO lleva tenant_id ni RLS (ver migración 0001 y la
nota en TenantRepository.get_by_slug). `tenant_modulos` sí es tenant-scoped.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    AuditMixin,
    Base,
    TenantMixin,
    UUIDPKMixin,
)


class TenantModel(UUIDPKMixin, Base):
    __tablename__ = "tenants"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    plan: Mapped[str] = mapped_column(String, nullable=False, server_default="free")
    estado: Mapped[str] = mapped_column(String, nullable=False, server_default="trial")
    configuracion: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    fecha_vencimiento_plan: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    actualizado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now()
    )


class TenantModuloModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "tenant_modulos"

    modulo: Mapped[str] = mapped_column(String, nullable=False)
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
    configuracion: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    fecha_activacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "modulo", name="uq_tenant_modulos_tenant_modulo"),
    )
