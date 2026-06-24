"""Repositorio SQLAlchemy del módulo tenants (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.tenants.domain.entities import Tenant, TenantModulo
from src.modules.tenants.domain.ports import TenantRepository
from src.modules.tenants.infrastructure.models import TenantModel, TenantModuloModel


def _to_entity(m: TenantModel) -> Tenant:
    return Tenant(
        id=m.id,
        nombre=m.nombre,
        slug=m.slug,
        plan=m.plan,
        estado=m.estado,
        configuracion=m.configuracion,
        fecha_vencimiento_plan=m.fecha_vencimiento_plan,
        creado_en=m.creado_en,
    )


class TenantRepositorySQLAlchemy(TenantRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, tenant: Tenant) -> None:
        self._session.add(
            TenantModel(
                id=tenant.id,
                nombre=tenant.nombre,
                slug=tenant.slug,
                plan=tenant.plan,
                estado=tenant.estado,
                configuracion=tenant.configuracion,
                fecha_vencimiento_plan=tenant.fecha_vencimiento_plan,
            )
        )
        await self._session.flush()

    async def get_by_id(self, tenant_id: UUID) -> Tenant | None:
        m = await self._session.get(TenantModel, tenant_id)
        return _to_entity(m) if m is not None else None

    async def get_by_slug(self, slug: str) -> Tenant | None:
        res = await self._session.execute(
            select(TenantModel).where(TenantModel.slug == slug)
        )
        m = res.scalar_one_or_none()
        return _to_entity(m) if m is not None else None

    async def add_modulo(self, modulo: TenantModulo) -> None:
        self._session.add(
            TenantModuloModel(
                id=modulo.id,
                tenant_id=modulo.tenant_id,
                modulo=modulo.modulo,
                activo=modulo.activo,
                configuracion=modulo.configuracion,
            )
        )
        await self._session.flush()
