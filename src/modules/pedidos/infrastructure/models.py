"""Modelos SQLAlchemy del módulo pedidos (capa infrastructure).

Incluye un `ecommerce_config` mínimo (whatsapp_numero) que pedidos necesita para
el Builder de WhatsApp. En Parte 3 el módulo e-commerce será dueño de esa tabla.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    DateTime,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    Base,
    TenantMixin,
    UUIDPKMixin,
)


class PedidoModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "pedidos"

    numero_pedido: Mapped[str] = mapped_column(String, nullable=False)
    cliente_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    sucursal_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    canal: Mapped[str] = mapped_column(String, nullable=False)
    estado: Mapped[str] = mapped_column(String, nullable=False, server_default="nuevo")
    lista_precios_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, server_default="0"
    )
    descuento_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, server_default="0"
    )
    total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, server_default="0"
    )
    moneda: Mapped[str] = mapped_column(String, nullable=False, server_default="BOB")
    notas_cliente: Mapped[str | None] = mapped_column(Text, nullable=True)
    notas_internas: Mapped[str | None] = mapped_column(Text, nullable=True)
    usuario_vendedor_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    actualizado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "numero_pedido", name="uq_pedidos_tenant_numero"),
    )


class PedidoItemModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "pedido_items"

    pedido_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    variante_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    nombre_snapshot: Mapped[str] = mapped_column(String, nullable=False)
    precio_snapshot: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    cantidad: Mapped[int] = mapped_column(Integer, nullable=False)
    descuento: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, server_default="0"
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class PedidoEstadoHistorialModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "pedido_estados_historial"

    pedido_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    estado_anterior: Mapped[str | None] = mapped_column(String, nullable=True)
    estado_nuevo: Mapped[str] = mapped_column(String, nullable=False)
    usuario_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    notas: Mapped[str | None] = mapped_column(String, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class EcommerceConfigModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "ecommerce_config"

    whatsapp_numero: Mapped[str | None] = mapped_column(String, nullable=True)
    whatsapp_mensaje_pedido_template: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        UniqueConstraint("tenant_id", name="uq_ecommerce_config_tenant"),
    )
