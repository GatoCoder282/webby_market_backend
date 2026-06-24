"""Entidades del módulo inventario (capa domain, pura)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.shared.domain.entity import Entity
from src.shared.domain.exceptions import ConflictError

TIPOS_MOVIMIENTO = ("entrada", "salida", "ajuste", "reserva", "liberacion")


class StockInsuficienteError(ConflictError):
    """No hay stock disponible suficiente para la operación."""

    code = "stock_insuficiente"


@dataclass(eq=False, kw_only=True)
class Inventario(Entity):
    tenant_id: UUID
    producto_id: UUID
    almacen_id: UUID
    variante_id: UUID | None = None
    stock_actual: int = 0
    stock_reservado: int = 0
    stock_minimo: int = 0
    stock_maximo: int | None = None

    @property
    def disponible(self) -> int:
        return self.stock_actual - self.stock_reservado

    @property
    def stock_bajo(self) -> bool:
        return self.stock_actual <= self.stock_minimo


@dataclass(eq=False, kw_only=True)
class MovimientoInventario(Entity):
    """Append-only: nunca se edita ni se borra."""

    tenant_id: UUID
    producto_id: UUID
    almacen_id: UUID
    tipo: str
    cantidad: int
    stock_anterior: int
    stock_nuevo: int
    variante_id: UUID | None = None
    referencia_tipo: str | None = None
    referencia_id: UUID | None = None
    motivo: str | None = None
    usuario_id: UUID | None = None
    creado_en: datetime | None = None
