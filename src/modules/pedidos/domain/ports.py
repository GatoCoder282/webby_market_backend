"""Ports del módulo pedidos (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from src.modules.pedidos.domain.entities import (
    Pedido,
    PedidoEstadoHistorial,
    PedidoItem,
)


@dataclass(frozen=True)
class FiltrosPedido:
    canal: str | None = None
    estado: str | None = None
    cliente_id: UUID | None = None
    vendedor_id: UUID | None = None
    limit: int = 50
    offset: int = 0


class PedidoRepository(ABC):
    @abstractmethod
    async def add(self, pedido: Pedido) -> None: ...
    @abstractmethod
    async def add_item(self, item: PedidoItem) -> None: ...
    @abstractmethod
    async def get_by_id(self, pedido_id: UUID) -> Pedido | None: ...
    @abstractmethod
    async def list_items(self, pedido_id: UUID) -> list[PedidoItem]: ...
    @abstractmethod
    async def update(self, pedido: Pedido) -> None: ...
    @abstractmethod
    async def add_historial(self, historial: PedidoEstadoHistorial) -> None: ...
    @abstractmethod
    async def listar(self, filtros: FiltrosPedido) -> list[Pedido]: ...
    @abstractmethod
    async def proximo_numero(self, anio: int) -> int:
        """Siguiente correlativo de pedido del tenant para el año dado."""

    @abstractmethod
    async def get_whatsapp_numero(self) -> str | None:
        """Número de WhatsApp del tenant (ecommerce_config)."""
