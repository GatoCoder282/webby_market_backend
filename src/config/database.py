"""Conexión a la base de datos (capa config).

Provee el engine async, la fábrica de sesiones y el helper que inyecta el tenant
actual para que las políticas RLS de PostgreSQL apliquen.
"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.config.settings import settings

# Importar el módulo de auditoría registra el listener `before_flush` que estampa
# creado_por / actualizado_por en cada flush (no se usa nada de aquí directamente).
from src.shared.infrastructure.persistence import audit  # noqa: F401

# Nombre del GUC (parámetro de sesión) que leen las políticas RLS:
#   USING (tenant_id = current_setting('app.current_tenant', true)::uuid)
TENANT_GUC = "app.current_tenant"

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,  # robustez ante conexiones serverless (Neon) caídas
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def set_tenant_guc(session: AsyncSession, tenant_id: UUID | str) -> None:
    """Setea el tenant actual a nivel de TRANSACCIÓN.

    Se usa ``set_config(key, value, is_local=true)`` en vez de ``SET`` para que
    la variable se descarte al cerrar la transacción y NO se filtre a la próxima
    request cuando la conexión vuelve al pool (Neon/pgbouncer en modo transacción).
    Debe invocarse dentro de una transacción abierta.
    """
    await session.execute(
        text("SELECT set_config(:k, :v, true)"),
        {"k": TENANT_GUC, "v": str(tenant_id)},
    )
