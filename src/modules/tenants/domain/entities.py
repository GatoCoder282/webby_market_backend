"""Entidades del módulo tenants (capa domain, pura)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.shared.domain.entity import Entity

# Estados y módulos válidos (según DBML)
ESTADOS_TENANT = ("activo", "suspendido", "trial", "cancelado")
MODULOS = ("ecommerce", "crm", "pos", "cms", "kiosko", "agente")


@dataclass(eq=False, kw_only=True)
class Tenant(Entity):
    nombre: str
    slug: str
    plan: str = "free"
    estado: str = "trial"
    configuracion: dict | None = None
    fecha_vencimiento_plan: datetime | None = None
    creado_en: datetime | None = None

    @property
    def esta_activo(self) -> bool:
        return self.estado in ("activo", "trial")


@dataclass(eq=False, kw_only=True)
class TenantModulo(Entity):
    tenant_id: UUID
    modulo: str
    activo: bool = True
    configuracion: dict | None = None
    fecha_activacion: datetime | None = None
