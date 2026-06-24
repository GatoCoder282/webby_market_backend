"""DTOs del módulo inventario (capa application)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.modules.inventario.domain.entities import Inventario, MovimientoInventario


@dataclass(frozen=True)
class InventarioDTO:
    producto_id: UUID
    variante_id: UUID | None
    almacen_id: UUID
    stock_actual: int
    stock_reservado: int
    disponible: int
    stock_minimo: int

    @classmethod
    def from_entity(cls, inv: Inventario) -> "InventarioDTO":
        return cls(
            producto_id=inv.producto_id, variante_id=inv.variante_id,
            almacen_id=inv.almacen_id, stock_actual=inv.stock_actual,
            stock_reservado=inv.stock_reservado, disponible=inv.disponible,
            stock_minimo=inv.stock_minimo,
        )


@dataclass(frozen=True)
class MovimientoDTO:
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    tipo: str
    cantidad: int
    stock_anterior: int
    stock_nuevo: int
    motivo: str | None
    referencia_tipo: str | None
    creado_en: datetime | None

    @classmethod
    def from_entity(cls, m: MovimientoInventario) -> "MovimientoDTO":
        return cls(
            id=m.id, producto_id=m.producto_id, variante_id=m.variante_id, tipo=m.tipo,
            cantidad=m.cantidad, stock_anterior=m.stock_anterior,
            stock_nuevo=m.stock_nuevo, motivo=m.motivo,
            referencia_tipo=m.referencia_tipo, creado_en=m.creado_en,
        )
