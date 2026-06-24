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
