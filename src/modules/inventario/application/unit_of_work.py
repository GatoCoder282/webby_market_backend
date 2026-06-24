"""Protocol de UoW para el módulo inventario (capa application)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.inventario.domain.ports import InventarioRepository
from src.modules.organizacion.domain.ports import AlmacenRepository


class InventarioUnitOfWork(Protocol):
    inventario: InventarioRepository
    almacenes: AlmacenRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "InventarioUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
