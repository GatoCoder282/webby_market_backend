"""Schemas Pydantic del módulo tenants (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class TenantResponse(BaseModel):
    id: UUID
    nombre: str
    slug: str
    plan: str
    estado: str
