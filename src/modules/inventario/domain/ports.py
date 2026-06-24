"""Ports del módulo inventario (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from src.modules.inventario.domain.entities import Inventario, MovimientoInventario


@dataclass(frozen=True)
class FiltrosMovimiento:
    producto_id: UUID | None = None
    tipo: str | None = None
    limit: int = 100
    offset: int = 0


class InventarioRepository(ABC):
    @abstractmethod
    async def get(
        self, producto_id: UUID, variante_id: UUID | None, almacen_id: UUID
    ) -> Inventario | None: ...
    @abstractmethod
    async def add(self, inventario: Inventario) -> None: ...
    @abstractmethod
    async def update(self, inventario: Inventario) -> None: ...
    @abstractmethod
    async def list_by_producto(self, producto_id: UUID) -> list[Inventario]: ...
    @abstractmethod
    async def list_stock_bajo(self) -> list[Inventario]: ...

    # Movimientos (append-only)
    @abstractmethod
    async def add_movimiento(self, movimiento: MovimientoInventario) -> None: ...
    @abstractmethod
    async def list_movimientos(
        self, filtros: FiltrosMovimiento
    ) -> list[MovimientoInventario]: ...
