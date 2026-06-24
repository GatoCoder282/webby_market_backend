"""Port: Unit of Work (capa domain).

Contrato de transacción atómica. Las implementaciones concretas (infrastructure)
agrupan varias operaciones de repositorio en una sola transacción de DB y exponen
los repositorios ya ligados a la misma sesión.

Es OBLIGATORIO para operaciones que tocan múltiples tablas (p.ej. confirmar venta:
estado de pedido + descuento de stock + movimiento de inventario, todo o nada).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID


class AbstractUnitOfWork(ABC):
    """Lifecycle transaccional. Los repositorios concretos se exponen como
    atributos en la implementación; cada módulo declara el sub-conjunto que
    necesita mediante un Protocol en su capa application."""

    async def __aenter__(self) -> "AbstractUnitOfWork":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        # Si no hubo commit explícito, se revierte. rollback() tras un commit
        # ya realizado es inocuo.
        await self.rollback()
        await self.close()

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...

    @abstractmethod
    async def close(self) -> None: ...

    @abstractmethod
    async def set_tenant(self, tenant_id: UUID | str) -> None:
        """Fija el tenant actual en la transacción (para que aplique RLS)."""
