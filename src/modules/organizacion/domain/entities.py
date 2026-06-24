"""Entidades del módulo organizacion (capa domain, pura).

Soporte mínimo de estructura organizacional (sucursales y almacenes) que el módulo
inventario necesita. CRUD completo y endpoints se agregan si el negocio lo requiere.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from src.shared.domain.entity import Entity


@dataclass(eq=False, kw_only=True)
class Sucursal(Entity):
    tenant_id: UUID
    nombre: str
    direccion: str | None = None
    ciudad: str | None = None
    telefono: str | None = None
    activa: bool = True
    es_principal: bool = False


@dataclass(eq=False, kw_only=True)
class Almacen(Entity):
    tenant_id: UUID
    sucursal_id: UUID
    nombre: str
    descripcion: str | None = None
    activo: bool = True
