"""Ports del módulo organizacion (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.modules.organizacion.domain.entities import Almacen, Sucursal


class SucursalRepository(ABC):
    @abstractmethod
    async def add(self, sucursal: Sucursal) -> None: ...

    @abstractmethod
    async def get_principal(self) -> Sucursal | None: ...


class AlmacenRepository(ABC):
    @abstractmethod
    async def add(self, almacen: Almacen) -> None: ...

    @abstractmethod
    async def get_by_id(self, almacen_id: UUID) -> Almacen | None: ...

    @abstractmethod
    async def get_principal(self) -> Almacen | None:
        """Almacén por defecto del tenant (primer almacén activo)."""
