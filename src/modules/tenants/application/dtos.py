"""DTOs del módulo tenants (capa application, agnósticos de framework)."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from src.modules.tenants.domain.entities import Tenant


@dataclass(frozen=True)
class TenantDTO:
    id: UUID
    nombre: str
    slug: str
    plan: str
    estado: str

    @classmethod
    def from_entity(cls, t: Tenant) -> "TenantDTO":
        return cls(id=t.id, nombre=t.nombre, slug=t.slug, plan=t.plan, estado=t.estado)
