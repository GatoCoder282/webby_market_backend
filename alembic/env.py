"""Entorno Alembic en modo async (asyncpg).

Basado en el template oficial `async` de Alembic. La URL y la metadata se toman de
la aplicación (src.config.settings + Base.metadata) para una única fuente de verdad.
"""

from __future__ import annotations

import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Asegurar que `src` sea importable al correr `alembic` desde la raíz del repo.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config.settings import settings  # noqa: E402
from src.shared.infrastructure.persistence.base_model import Base  # noqa: E402

# Importar los modelos para poblar Base.metadata (necesario para autogenerate).
import src.modules.tenants.infrastructure.models  # noqa: E402,F401
import src.modules.usuarios.infrastructure.models  # noqa: E402,F401
import src.modules.catalogo.infrastructure.models  # noqa: E402,F401
import src.modules.organizacion.infrastructure.models  # noqa: E402,F401
import src.modules.precios.infrastructure.models  # noqa: E402,F401
import src.modules.inventario.infrastructure.models  # noqa: E402,F401
import src.modules.crm.infrastructure.models  # noqa: E402,F401
import src.modules.pedidos.infrastructure.models  # noqa: E402,F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    # Inyectamos la URL directamente en la sección (evita interpolación de
    # configparser si la URL contiene '%').
    section = config.get_section(config.config_ini_section, {})
    section["sqlalchemy.url"] = settings.database_url

    connectable = async_engine_from_config(
        section, prefix="sqlalchemy.", poolclass=pool.NullPool
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
