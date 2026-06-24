"""Protocol de Unit of Work que necesitan los use cases de tenants (capa application).

Declara solo el sub-conjunto de repositorios requerido. La implementación concreta
(infrastructure) lo satisface estructuralmente.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.tenants.domain.ports import TenantRepository


class TenantUnitOfWork(Protocol):
    tenants: TenantRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "TenantUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
