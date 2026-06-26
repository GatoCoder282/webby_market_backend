"""Fixtures de tests de integración (PostgreSQL local real).

Requiere la variable de entorno TEST_DATABASE_URL apuntando a una base de datos
de PRUEBAS (p.ej. webby_test), cuyo rol NO sea superusuario para que aplique RLS.
Si no está definida, los tests de integración se SALTAN automáticamente.

    set TEST_DATABASE_URL=postgresql+asyncpg://webby_app:webby_app@localhost:5432/webby_test
    poetry run pytest tests/integration
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from decimal import Decimal

from src.modules.catalogo.domain.entities import Producto
from src.modules.inventario.application.services import InventarioService
from src.modules.organizacion.domain.entities import Almacen, Sucursal
from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.modules.tenants.domain.entities import Tenant
from src.modules.usuarios.domain.entities import Rol, Usuario, UsuarioRol
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
PROJECT_ROOT = Path(__file__).resolve().parents[2]

requires_db = pytest.mark.skipif(
    TEST_DATABASE_URL is None,
    reason="Define TEST_DATABASE_URL (DB de pruebas) para correr tests de integración.",
)

_ALL_TABLES = (
    "tenant_modulos",
    "usuario_roles",
    "sesiones",
    "usuarios",
    "roles",
    "productos",
    "categorias",
    "marcas",
    "tenants",
    # Tablas GLOBALES (sin tenant_id): el CASCADE de tenants NO las alcanza, así que
    # se truncan explícitamente para aislar los tests de e-commerce.
    "cuentas_clientes_web",
)


@pytest.fixture(scope="session", autouse=True)
def _migrate_test_db() -> None:
    """Aplica las migraciones (incluye RLS) a la DB de pruebas, una vez por sesión."""
    if TEST_DATABASE_URL is None:
        yield
        return
    env = {**os.environ, "DATABASE_URL": TEST_DATABASE_URL}
    subprocess.run(
        [sys.executable, "-c", "from alembic.config import main; main(['upgrade', 'head'])"],
        cwd=str(PROJECT_ROOT),
        env=env,
        check=True,
    )
    yield


@pytest_asyncio.fixture
async def test_engine():  # noqa: ANN201
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def test_session_factory(test_engine) -> async_sessionmaker[AsyncSession]:  # noqa: ANN001
    return async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )


@pytest_asyncio.fixture(autouse=True)
async def clean_db(test_engine):  # noqa: ANN001, ANN201
    """Trunca todas las tablas antes de cada test (aislamiento)."""
    async with test_engine.begin() as conn:
        await conn.execute(
            text(f"TRUNCATE {', '.join(_ALL_TABLES)} RESTART IDENTITY CASCADE")
        )
    yield


@pytest_asyncio.fixture
async def seed_tenant(test_session_factory):  # noqa: ANN001, ANN201
    """Devuelve un helper para crear tenant + rol + usuario en la DB de pruebas."""

    hasher = BcryptPasswordHasher()

    async def _seed(
        slug: str, email: str, password: str, rol: str = "admin"
    ) -> tuple[Tenant, Usuario]:
        async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
            tenant = Tenant(nombre=slug, slug=slug, estado="activo")
            await uow.tenants.add(tenant)
            await uow.set_tenant(tenant.id)
            rol_ent = Rol(tenant_id=tenant.id, nombre=rol, es_sistema=True)
            await uow.roles.add(rol_ent)
            usuario = Usuario(
                tenant_id=tenant.id,
                email=email,
                password_hash=hasher.hash(password),
                nombre="Admin",
            )
            await uow.usuarios.add(usuario)
            await uow.roles.asignar_a_usuario(
                UsuarioRol(
                    tenant_id=tenant.id, usuario_id=usuario.id, rol_id=rol_ent.id
                )
            )
            await uow.commit()
            return tenant, usuario

    return _seed


@pytest_asyncio.fixture
async def client(test_session_factory):  # noqa: ANN001, ANN201
    """Cliente HTTP contra la app, con get_uow apuntando a la DB de pruebas."""
    from src.main import app
    from src.shared.infrastructure.api.deps import get_uow

    app.dependency_overrides[get_uow] = lambda: SqlAlchemyUnitOfWork(
        test_session_factory
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def preparar(test_session_factory):  # noqa: ANN001, ANN201
    """Helper: crea (lista default + almacén + producto + precio + stock) para un tenant."""
    service = InventarioService()

    async def _crear(
        tenant_id, *, sku: str, nombre: str, precio: float, stock: int
    ) -> dict:
        async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
            await uow.set_tenant(tenant_id)
            lista = await uow.precios.get_default_lista()
            if lista is None:
                lista = ListaDePrecios(
                    tenant_id=tenant_id, nombre="Precio Público", es_default=True
                )
                await uow.precios.add_lista(lista)
            almacen = await uow.almacenes.get_principal()
            if almacen is None:
                sucursal = Sucursal(
                    tenant_id=tenant_id, nombre="Sucursal", es_principal=True
                )
                await uow.sucursales.add(sucursal)
                almacen = Almacen(
                    tenant_id=tenant_id, sucursal_id=sucursal.id, nombre="Almacén"
                )
                await uow.almacenes.add(almacen)
            producto = Producto(
                tenant_id=tenant_id, sku=sku, nombre=nombre, slug=sku.lower()
            )
            await uow.productos.add(producto)
            await uow.precios.upsert_precio(Precio(
                tenant_id=tenant_id, producto_id=producto.id,
                lista_precios_id=lista.id, precio=Decimal(str(precio)),
            ))
            if stock:
                await service.entrada(
                    uow, tenant_id=tenant_id, producto_id=producto.id,
                    almacen_id=almacen.id, cantidad=stock,
                )
            await uow.commit()
            return {
                "producto_id": producto.id,
                "lista_id": lista.id,
                "almacen_id": almacen.id,
            }

    return _crear
