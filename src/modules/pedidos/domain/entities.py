"""Entidades del módulo pedidos (capa domain, pura).

Incluye la máquina de estados del pedido validada en el dominio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.shared.domain.entity import Entity
from src.shared.domain.exceptions import ConflictError

CANALES = ("ecommerce", "presencial", "whatsapp", "pos", "kiosko", "agente")

# Transiciones válidas de la máquina de estados.
TRANSICIONES: dict[str, set[str]] = {
    "borrador": {"nuevo", "cancelado"},
    "nuevo": {"en_coordinacion", "confirmado", "cancelado"},
    "en_coordinacion": {"confirmado", "cancelado"},
    "confirmado": {"en_preparacion"},
    "en_preparacion": {"enviado"},
    "enviado": {"entregado"},
    "entregado": set(),
    "cancelado": set(),
}
ESTADOS_CANCELABLES = {"borrador", "nuevo", "en_coordinacion"}


class TransicionInvalidaError(ConflictError):
    """Transición de estado no permitida por la máquina de estados."""

    code = "transicion_invalida"


class PedidoYaConfirmadoError(ConflictError):
    """El pedido ya fue confirmado."""

    code = "pedido_ya_confirmado"


@dataclass(eq=False, kw_only=True)
class PedidoItem(Entity):
    tenant_id: UUID
    pedido_id: UUID
    producto_id: UUID
    nombre_snapshot: str
    precio_snapshot: Decimal
    cantidad: int
    variante_id: UUID | None = None
    descuento: Decimal = Decimal("0")
    subtotal: Decimal = Decimal("0")

    def calcular_subtotal(self) -> Decimal:
        self.subtotal = self.precio_snapshot * self.cantidad - self.descuento
        return self.subtotal


@dataclass(eq=False, kw_only=True)
class Pedido(Entity):
    tenant_id: UUID
    numero_pedido: str
    canal: str
    estado: str = "nuevo"
    cliente_id: UUID | None = None
    sucursal_id: UUID | None = None
    lista_precios_id: UUID | None = None
    subtotal: Decimal = Decimal("0")
    descuento_total: Decimal = Decimal("0")
    total: Decimal = Decimal("0")
    moneda: str = "BOB"
    notas_cliente: str | None = None
    notas_internas: str | None = None
    usuario_vendedor_id: UUID | None = None
    creado_en: datetime | None = None
    items: list[PedidoItem] = field(default_factory=list)

    def puede_transicionar_a(self, nuevo_estado: str) -> bool:
        return nuevo_estado in TRANSICIONES.get(self.estado, set())

    def cambiar_estado(self, nuevo_estado: str) -> str:
        if not self.puede_transicionar_a(nuevo_estado):
            raise TransicionInvalidaError(
                f"No se puede pasar de '{self.estado}' a '{nuevo_estado}'."
            )
        anterior = self.estado
        self.estado = nuevo_estado
        return anterior

    def recalcular_totales(self) -> None:
        self.subtotal = sum(
            (item.calcular_subtotal() for item in self.items), Decimal("0")
        )
        self.total = self.subtotal - self.descuento_total


@dataclass(eq=False, kw_only=True)
class PedidoEstadoHistorial(Entity):
    tenant_id: UUID
    pedido_id: UUID
    estado_nuevo: str
    estado_anterior: str | None = None
    usuario_id: UUID | None = None
    notas: str | None = None
    creado_en: datetime | None = None
