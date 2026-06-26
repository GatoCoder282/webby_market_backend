"""Modelos SQLAlchemy del módulo precios (capa infrastructure).

El módulo precios es dueño de la tabla `cliente_listas_precios` (asignación de
lista a cliente) porque la Strategy de precios la lee. La escritura (asignar) la
dispara el CRM vía este mismo repositorio.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    AuditMixin,
    Base,
    SoftDeleteMixin,
    TenantMixin,
    UUIDPKMixin,
)


class ListaDePreciosModel(UUIDPKMixin, TenantMixin, AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = "listas_de_precios"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    es_default: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    # Tipo de cliente al que aplica la lista (publico | profesional | null). Lo usa
    # el admin para identificar qué lista asignar manualmente (activación profesional).
    tipo_cliente: Mapped[str | None] = mapped_column(String, nullable=True)
    moneda: Mapped[str] = mapped_column(String, nullable=False, server_default="BOB")
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        UniqueConstraint("tenant_id", "nombre", name="uq_listas_tenant_nombre"),
    )


class PrecioModel(UUIDPKMixin, TenantMixin, AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = "precios"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    variante_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    lista_precios_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    precio: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    precio_comparacion: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    valido_desde: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    valido_hasta: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ClienteListaPreciosModel(UUIDPKMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "cliente_listas_precios"

    cliente_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    lista_precios_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
