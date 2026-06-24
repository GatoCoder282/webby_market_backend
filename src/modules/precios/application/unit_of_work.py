"""Protocol de UoW para el módulo precios (capa application)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.precios.domain.ports import PreciosRepository


class PreciosUnitOfWork(Protocol):
    precios: PreciosRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "PreciosUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
