"""Unit of Work concreto sobre SQLAlchemy async (capa infrastructure).

Agrupa operaciones en una sola transacción y expone los repositorios ligados a la
misma sesión. `set_tenant` fija el tenant para que apliquen las políticas RLS y, a
la vez, lo guarda en session.info para el filtro de aplicación de los repos.

Patrón de uso (en cada use case):
    async with uow:
        await uow.set_tenant(tenant_id)
        ...                       # operaciones
        await uow.commit()        # commit ÚNICO al final
Tras el commit la variable RLS (transaccional) se descarta: construir los DTOs de
respuesta a partir de las entidades en memoria, no con nuevas queries post-commit.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.config.database import set_tenant_guc
from src.modules.catalogo.infrastructure.repository import ProductoRepositorySQLAlchemy
from src.modules.tenants.infrastructure.repository import TenantRepositorySQLAlchemy
from src.modules.usuarios.infrastructure.repositories import (
    RolRepositorySQLAlchemy,
    SesionRepositorySQLAlchemy,
    UsuarioRepositorySQLAlchemy,
)
from src.shared.domain.ports.unit_of_work import AbstractUnitOfWork


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.session = self._session_factory()
        # Repositorios de todos los módulos, ligados a esta sesión/transacción.
        self.tenants = TenantRepositorySQLAlchemy(self.session)
        self.usuarios = UsuarioRepositorySQLAlchemy(self.session)
        self.roles = RolRepositorySQLAlchemy(self.session)
        self.sesiones = SesionRepositorySQLAlchemy(self.session)
        self.productos = ProductoRepositorySQLAlchemy(self.session)
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.rollback()
        await self.close()

    async def commit(self) -> None:
        assert self.session is not None
        await self.session.commit()

    async def rollback(self) -> None:
        if self.session is not None:
            await self.session.rollback()

    async def close(self) -> None:
        if self.session is not None:
            await self.session.close()
            self.session = None

    async def set_tenant(self, tenant_id: UUID | str) -> None:
        assert self.session is not None
        tid = tenant_id if isinstance(tenant_id, UUID) else UUID(str(tenant_id))
        self.session.info["tenant_id"] = tid
        await set_tenant_guc(self.session, tid)
