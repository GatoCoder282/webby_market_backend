"""Modelos SQLAlchemy del módulo inventario (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    Base,
    TenantMixin,
    UUIDPKMixin,
)


class InventarioModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "inventario"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    variante_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    almacen_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    stock_actual: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    stock_reservado: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    stock_minimo: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    stock_maximo: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "producto_id", "variante_id", "almacen_id",
            name="uq_inventario_tenant_prod_var_alm",
        ),
    )


class MovimientoInventarioModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "movimientos_inventario"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    variante_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    almacen_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    tipo: Mapped[str] = mapped_column(String, nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_anterior: Mapped[int] = mapped_column(Integer, nullable=False)
    stock_nuevo: Mapped[int] = mapped_column(Integer, nullable=False)
    referencia_tipo: Mapped[str | None] = mapped_column(String, nullable=True)
    referencia_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    motivo: Mapped[str | None] = mapped_column(String, nullable=True)
    usuario_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
