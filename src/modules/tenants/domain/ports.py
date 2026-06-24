"""Ports del módulo tenants (capa domain).

Interfaces de repositorio. La implementación concreta vive en infrastructure.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.modules.tenants.domain.entities import Tenant, TenantModulo


class TenantRepository(ABC):
    @abstractmethod
    async def add(self, tenant: Tenant) -> None: ...

    @abstractmethod
    async def get_by_id(self, tenant_id: UUID) -> Tenant | None: ...

    @abstractmethod
    async def get_by_slug(self, slug: str) -> Tenant | None:
        """Resuelve un tenant por slug. NOTA: la tabla `tenants` no lleva RLS
        (es el registro raíz), por eso es seguro consultarla durante el login
        antes de fijar el contexto de tenant."""

    @abstractmethod
    async def add_modulo(self, modulo: TenantModulo) -> None: ...
