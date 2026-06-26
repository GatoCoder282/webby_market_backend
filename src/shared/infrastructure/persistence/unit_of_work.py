"""Unit of Work concreto sobre SQLAlchemy async (capa infrastructure).

Agrupa operaciones en una sola transacción y expone los repositorios de TODOS los
módulos ligados a la misma sesión. `set_tenant` fija el tenant para que apliquen
las políticas RLS y lo guarda en session.info para el filtro de aplicación.

Patrón de uso (en cada use case):
    async with uow:
        await uow.set_tenant(tenant_id)
        ...                       # operaciones
        await uow.commit()        # commit ÚNICO al final
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.config.database import set_tenant_guc
from src.modules.catalogo.infrastructure.repository import (
    CategoriaRepositorySQLAlchemy,
    EtiquetaRepositorySQLAlchemy,
    MarcaRepositorySQLAlchemy,
    ProductoRepositorySQLAlchemy,
)
from src.modules.crm.infrastructure.repository import (
    ClienteRepositorySQLAlchemy,
    SegmentoRepositorySQLAlchemy,
)
from src.modules.ecommerce.infrastructure.repository import (
    CarritoRepositorySQLAlchemy,
    CuentaClienteWebRepositorySQLAlchemy,
    TokenCuentaWebRepositorySQLAlchemy,
)
from src.modules.inventario.infrastructure.repository import (
    InventarioRepositorySQLAlchemy,
)
from src.modules.organizacion.infrastructure.repositories import (
    AlmacenRepositorySQLAlchemy,
    SucursalRepositorySQLAlchemy,
)
from src.modules.pedidos.infrastructure.repository import PedidoRepositorySQLAlchemy
from src.modules.precios.infrastructure.repository import PreciosRepositorySQLAlchemy
from src.modules.tenants.infrastructure.repository import TenantRepositorySQLAlchemy
from src.modules.usuarios.infrastructure.repositories import (
    PasswordResetTokenRepositorySQLAlchemy,
    RolRepositorySQLAlchemy,
    SesionRepositorySQLAlchemy,
    UsuarioRepositorySQLAlchemy,
)
from src.shared.domain.ports.unit_of_work import AbstractUnitOfWork
from src.shared.infrastructure.persistence.audit import current_actor


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self.session = self._session_factory()
        # Núcleo (Parte 1)
        self.tenants = TenantRepositorySQLAlchemy(self.session)
        self.usuarios = UsuarioRepositorySQLAlchemy(self.session)
        self.roles = RolRepositorySQLAlchemy(self.session)
        self.sesiones = SesionRepositorySQLAlchemy(self.session)
        self.password_reset_tokens = PasswordResetTokenRepositorySQLAlchemy(self.session)
        # Catálogo
        self.productos = ProductoRepositorySQLAlchemy(self.session)
        self.categorias = CategoriaRepositorySQLAlchemy(self.session)
        self.marcas = MarcaRepositorySQLAlchemy(self.session)
        self.etiquetas = EtiquetaRepositorySQLAlchemy(self.session)
        # Precios / inventario / organizacion / crm / pedidos (Parte 2)
        self.precios = PreciosRepositorySQLAlchemy(self.session)
        self.inventario = InventarioRepositorySQLAlchemy(self.session)
        self.sucursales = SucursalRepositorySQLAlchemy(self.session)
        self.almacenes = AlmacenRepositorySQLAlchemy(self.session)
        self.clientes = ClienteRepositorySQLAlchemy(self.session)
        self.segmentos = SegmentoRepositorySQLAlchemy(self.session)
        self.pedidos = PedidoRepositorySQLAlchemy(self.session)
        # E-commerce (Parte 3)
        self.cuentas_web = CuentaClienteWebRepositorySQLAlchemy(self.session)
        self.tokens_cuenta_web = TokenCuentaWebRepositorySQLAlchemy(self.session)
        self.carritos = CarritoRepositorySQLAlchemy(self.session)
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
        # Vuelca el actor del request (lo setea get_current_principal) a la sesión
        # para que el listener de auditoría estampe creado_por / actualizado_por.
        # Sólo si no se fijó ya explícitamente con set_actor.
        self.session.info.setdefault("actor_id", current_actor.get())
        await set_tenant_guc(self.session, tid)

    async def set_actor(self, actor_id: UUID | None) -> None:
        """Fija explícitamente el actor de auditoría (seed, jobs, tests). En los
        requests HTTP normalmente no hace falta: set_tenant lo toma del ContextVar."""
        assert self.session is not None
        self.session.info["actor_id"] = actor_id
