"""Entidades del módulo precios (capa domain, pura)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.shared.domain.entity import Entity


@dataclass(eq=False, kw_only=True)
class ListaDePrecios(Entity):
    tenant_id: UUID
    nombre: str
    es_default: bool = False
    # Tipo de cliente al que aplica (publico | profesional | None). Sirve para que
    # el admin identifique qué lista asignar manualmente (activación profesional).
    # NO activa precios por sí solo: la asignación al cliente sigue siendo manual.
    tipo_cliente: str | None = None
    moneda: str = "BOB"
    activa: bool = True


@dataclass(eq=False, kw_only=True)
class Precio(Entity):
    tenant_id: UUID
    producto_id: UUID
    lista_precios_id: UUID
    precio: Decimal
    variante_id: UUID | None = None
    precio_comparacion: Decimal | None = None
    activo: bool = True
    valido_desde: datetime | None = None
    valido_hasta: datetime | None = None

    def vigente(self, ahora: datetime) -> bool:
        if not self.activo:
            return False
        if self.valido_desde is not None and ahora < self.valido_desde:
            return False
        if self.valido_hasta is not None and ahora > self.valido_hasta:
            return False
        return True
