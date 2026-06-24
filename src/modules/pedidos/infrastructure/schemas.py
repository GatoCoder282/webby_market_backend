"""Schemas Pydantic del módulo pedidos (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class ItemPedidoSchema(BaseModel):
    producto_id: UUID
    cantidad: int = Field(gt=0)
    variante_id: UUID | None = None
    descuento: Decimal = Decimal("0")


class CrearPedidoRequest(BaseModel):
    canal: str = "ecommerce"
    items: list[ItemPedidoSchema]
    cliente_id: UUID | None = None
    notas_cliente: str | None = None
    descuento_total: Decimal = Decimal("0")


class VentaPresencialRequest(BaseModel):
    items: list[ItemPedidoSchema]
    cliente_id: UUID | None = None
    notas_cliente: str | None = None
    descuento_total: Decimal = Decimal("0")


class CambiarEstadoRequest(BaseModel):
    nuevo_estado: str
    notas: str | None = None


class CancelarRequest(BaseModel):
    motivo: str | None = None


class PedidoItemResponse(BaseModel):
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    nombre_snapshot: str
    precio_snapshot: Decimal
    cantidad: int
    descuento: Decimal
    subtotal: Decimal


class PedidoResponse(BaseModel):
    id: UUID
    numero_pedido: str
    canal: str
    estado: str
    cliente_id: UUID | None
    subtotal: Decimal
    descuento_total: Decimal
    total: Decimal
    moneda: str
    creado_en: datetime | None


class PedidoDetalleResponse(PedidoResponse):
    notas_cliente: str | None
    notas_internas: str | None
    items: list[PedidoItemResponse]


class WhatsAppResponse(BaseModel):
    url: str
