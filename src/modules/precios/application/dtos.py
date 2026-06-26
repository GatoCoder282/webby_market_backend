"""DTOs del módulo precios (capa application)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from src.modules.precios.domain.entities import ListaDePrecios, Precio


@dataclass(frozen=True)
class ListaDePreciosDTO:
    id: UUID
    nombre: str
    es_default: bool
    tipo_cliente: str | None
    moneda: str
    activa: bool

    @classmethod
    def from_entity(cls, lista: ListaDePrecios) -> "ListaDePreciosDTO":
        return cls(
            id=lista.id, nombre=lista.nombre, es_default=lista.es_default,
            tipo_cliente=lista.tipo_cliente, moneda=lista.moneda, activa=lista.activa,
        )


@dataclass(frozen=True)
class PrecioDTO:
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    lista_precios_id: UUID
    precio: Decimal
    precio_comparacion: Decimal | None
    activo: bool

    @classmethod
    def from_entity(cls, p: Precio) -> "PrecioDTO":
        return cls(
            id=p.id, producto_id=p.producto_id, variante_id=p.variante_id,
            lista_precios_id=p.lista_precios_id, precio=p.precio,
            precio_comparacion=p.precio_comparacion, activo=p.activo,
        )
