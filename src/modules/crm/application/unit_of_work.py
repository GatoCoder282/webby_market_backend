"""Protocol de UoW para el módulo CRM (capa application).

Incluye `precios` porque AsignarListaDePrecios escribe la asignación cliente→lista
(tabla propiedad del módulo precios).
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.crm.domain.ports import ClienteRepository, SegmentoRepository
from src.modules.precios.domain.ports import PreciosRepository


class CrmUnitOfWork(Protocol):
    clientes: ClienteRepository
    segmentos: SegmentoRepository
    precios: PreciosRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "CrmUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
