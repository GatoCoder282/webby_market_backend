"""Ports del módulo CRM (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from src.modules.crm.domain.entities import (
    Cliente,
    ClienteContacto,
    ClienteDireccion,
    Segmento,
)


@dataclass(frozen=True)
class FiltrosCliente:
    tipo: str | None = None
    origen: str | None = None
    busqueda: str | None = None  # nombre / código / email
    limit: int = 50
    offset: int = 0


class ClienteRepository(ABC):
    @abstractmethod
    async def add(self, cliente: Cliente) -> None: ...
    @abstractmethod
    async def get_by_id(self, cliente_id: UUID) -> Cliente | None: ...
    @abstractmethod
    async def get_by_email(self, email: str) -> Cliente | None: ...
    @abstractmethod
    async def get_by_cuenta(self, cuenta_cliente_id: UUID) -> Cliente | None: ...
    @abstractmethod
    async def update(self, cliente: Cliente) -> None: ...
    @abstractmethod
    async def listar(self, filtros: FiltrosCliente) -> list[Cliente]: ...
    @abstractmethod
    async def proximo_codigo_num(self) -> int:
        """Devuelve el siguiente número de código de cliente para el tenant."""

    # Direcciones
    @abstractmethod
    async def add_direccion(self, direccion: ClienteDireccion) -> None: ...
    @abstractmethod
    async def get_direccion(self, direccion_id: UUID) -> ClienteDireccion | None: ...
    @abstractmethod
    async def list_direcciones(self, cliente_id: UUID) -> list[ClienteDireccion]: ...
    @abstractmethod
    async def update_direccion(self, direccion: ClienteDireccion) -> None: ...
    @abstractmethod
    async def delete_direccion(self, direccion_id: UUID) -> None: ...
    @abstractmethod
    async def clear_direccion_principal(self, cliente_id: UUID) -> None: ...

    # Contactos
    @abstractmethod
    async def add_contacto(self, contacto: ClienteContacto) -> None: ...
    @abstractmethod
    async def get_contacto(self, contacto_id: UUID) -> ClienteContacto | None: ...
    @abstractmethod
    async def list_contactos(self, cliente_id: UUID) -> list[ClienteContacto]: ...
    @abstractmethod
    async def delete_contacto(self, contacto_id: UUID) -> None: ...


class SegmentoRepository(ABC):
    @abstractmethod
    async def add(self, segmento: Segmento) -> None: ...
    @abstractmethod
    async def get_by_id(self, segmento_id: UUID) -> Segmento | None: ...
    @abstractmethod
    async def listar(self) -> list[Segmento]: ...
    @abstractmethod
    async def asignar_cliente(
        self, segmento_id: UUID, cliente_id: UUID, manual: bool = True
    ) -> None: ...
    @abstractmethod
    async def list_por_cliente(self, cliente_id: UUID) -> list[Segmento]: ...
