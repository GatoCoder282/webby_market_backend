"""DTOs del módulo pedidos (capa application)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.modules.pedidos.domain.entities import Pedido, PedidoItem


@dataclass(frozen=True)
class ItemPedidoInput:
    producto_id: UUID
    cantidad: int
    variante_id: UUID | None = None
    descuento: Decimal = Decimal("0")


@dataclass(frozen=True)
class PedidoItemDTO:
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    nombre_snapshot: str
    precio_snapshot: Decimal
    cantidad: int
    descuento: Decimal
    subtotal: Decimal

    @classmethod
    def from_entity(cls, i: PedidoItem) -> "PedidoItemDTO":
        return cls(
            id=i.id, producto_id=i.producto_id, variante_id=i.variante_id,
            nombre_snapshot=i.nombre_snapshot, precio_snapshot=i.precio_snapshot,
            cantidad=i.cantidad, descuento=i.descuento, subtotal=i.subtotal,
        )


@dataclass(frozen=True)
class PedidoDTO:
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

    @classmethod
    def from_entity(cls, p: Pedido) -> "PedidoDTO":
        return cls(
            id=p.id, numero_pedido=p.numero_pedido, canal=p.canal, estado=p.estado,
            cliente_id=p.cliente_id, subtotal=p.subtotal,
            descuento_total=p.descuento_total, total=p.total, moneda=p.moneda,
            creado_en=p.creado_en,
        )


@dataclass(frozen=True)
class PedidoDetalleDTO:
    pedido: PedidoDTO
    notas_cliente: str | None
    notas_internas: str | None
    items: list[PedidoItemDTO] = field(default_factory=list)

    @classmethod
    def from_entity(cls, p: Pedido) -> "PedidoDetalleDTO":
        return cls(
            pedido=PedidoDTO.from_entity(p),
            notas_cliente=p.notas_cliente,
            notas_internas=p.notas_internas,
            items=[PedidoItemDTO.from_entity(i) for i in p.items],
        )
