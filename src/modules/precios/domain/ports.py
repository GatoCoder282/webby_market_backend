"""Ports del módulo precios (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.modules.precios.domain.entities import ListaDePrecios, Precio


class PreciosRepository(ABC):
    # Listas de precios
    @abstractmethod
    async def add_lista(self, lista: ListaDePrecios) -> None: ...
    @abstractmethod
    async def get_lista(self, lista_id: UUID) -> ListaDePrecios | None: ...
    @abstractmethod
    async def get_default_lista(self) -> ListaDePrecios | None: ...
    @abstractmethod
    async def listar_listas(self) -> list[ListaDePrecios]: ...
    @abstractmethod
    async def update_lista(self, lista: ListaDePrecios) -> None: ...
    @abstractmethod
    async def unset_default_listas(self) -> None:
        """Marca todas las listas del tenant como no-default (invariante: una sola)."""

    # Precios
    @abstractmethod
    async def upsert_precio(self, precio: Precio) -> None: ...
    @abstractmethod
    async def get_precio(
        self, lista_id: UUID, producto_id: UUID, variante_id: UUID | None
    ) -> Precio | None: ...
    @abstractmethod
    async def listar_por_producto(self, producto_id: UUID) -> list[Precio]: ...

    # Asignación de lista a cliente (tabla cliente_listas_precios)
    @abstractmethod
    async def get_lista_asignada(self, cliente_id: UUID) -> UUID | None: ...
    @abstractmethod
    async def asignar_lista_a_cliente(self, cliente_id: UUID, lista_id: UUID) -> None: ...
