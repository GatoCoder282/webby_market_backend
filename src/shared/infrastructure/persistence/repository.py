"""Base de repositorios SQLAlchemy (capa infrastructure).

Provee acceso al tenant actual (guardado en session.info por el UoW) para aplicar
el filtro de aplicación por tenant como defensa adicional a las políticas RLS.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


class SQLAlchemyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @property
    def _tenant_id(self) -> UUID | None:
        """tenant_id del request actual (lo setea UoW.set_tenant)."""
        return self._session.info.get("tenant_id")
