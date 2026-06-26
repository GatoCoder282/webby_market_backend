"""DTOs del módulo ecommerce (capa application)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID

from src.modules.ecommerce.domain.entities import Carrito, CuentaClienteWeb


@dataclass(frozen=True)
class CuentaWebDTO:
    id: UUID
    email: str
    verificado: bool
    nombre: str | None
    telefono: str | None
    tipo_declarado: str | None

    @classmethod
    def from_entity(cls, c: CuentaClienteWeb) -> "CuentaWebDTO":
        return cls(
            id=c.id, email=c.email, verificado=c.verificado, nombre=c.nombre,
            telefono=c.telefono, tipo_declarado=c.tipo_declarado,
        )


@dataclass(frozen=True)
class TokensWebDTO:
    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class CarritoItemDTO:
    producto_id: UUID
    variante_id: UUID | None
    cantidad: int
    nombre_snapshot: str | None
    precio_snapshot: Decimal | None


@dataclass(frozen=True)
class CarritoDTO:
    id: UUID
    items: list[CarritoItemDTO] = field(default_factory=list)

    @classmethod
    def from_entity(cls, carrito: Carrito) -> "CarritoDTO":
        return cls(
            id=carrito.id,
            items=[
                CarritoItemDTO(
                    producto_id=i.producto_id, variante_id=i.variante_id,
                    cantidad=i.cantidad, nombre_snapshot=i.nombre_snapshot,
                    precio_snapshot=i.precio_snapshot,
                )
                for i in carrito.items
            ],
        )
