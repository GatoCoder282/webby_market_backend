"""Repositorios SQLAlchemy del módulo organizacion (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select

from src.modules.organizacion.domain.entities import Almacen, Sucursal
from src.modules.organizacion.domain.ports import (
    AlmacenRepository,
    SucursalRepository,
)
from src.modules.organizacion.infrastructure.models import AlmacenModel, SucursalModel
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


class SucursalRepositorySQLAlchemy(SQLAlchemyRepository, SucursalRepository):
    async def add(self, sucursal: Sucursal) -> None:
        self._session.add(
            SucursalModel(
                id=sucursal.id,
                tenant_id=sucursal.tenant_id,
                nombre=sucursal.nombre,
                direccion=sucursal.direccion,
                ciudad=sucursal.ciudad,
                telefono=sucursal.telefono,
                activa=sucursal.activa,
                es_principal=sucursal.es_principal,
            )
        )
        await self._session.flush()

    async def get_principal(self) -> Sucursal | None:
        stmt = select(SucursalModel).where(SucursalModel.activa.is_(True))
        if self._tenant_id is not None:
            stmt = stmt.where(SucursalModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(
            SucursalModel.es_principal.desc(), SucursalModel.nombre.asc()
        )
        m = (await self._session.execute(stmt)).scalars().first()
        if m is None:
            return None
        return Sucursal(
            id=m.id,
            tenant_id=m.tenant_id,
            nombre=m.nombre,
            direccion=m.direccion,
            ciudad=m.ciudad,
            telefono=m.telefono,
            activa=m.activa,
            es_principal=m.es_principal,
        )


def _almacen_to_entity(m: AlmacenModel) -> Almacen:
    return Almacen(
        id=m.id,
        tenant_id=m.tenant_id,
        sucursal_id=m.sucursal_id,
        nombre=m.nombre,
        descripcion=m.descripcion,
        activo=m.activo,
    )


class AlmacenRepositorySQLAlchemy(SQLAlchemyRepository, AlmacenRepository):
    async def add(self, almacen: Almacen) -> None:
        self._session.add(
            AlmacenModel(
                id=almacen.id,
                tenant_id=almacen.tenant_id,
                sucursal_id=almacen.sucursal_id,
                nombre=almacen.nombre,
                descripcion=almacen.descripcion,
                activo=almacen.activo,
            )
        )
        await self._session.flush()

    async def get_by_id(self, almacen_id: UUID) -> Almacen | None:
        stmt = select(AlmacenModel).where(AlmacenModel.id == almacen_id)
        if self._tenant_id is not None:
            stmt = stmt.where(AlmacenModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _almacen_to_entity(m) if m is not None else None

    async def get_principal(self) -> Almacen | None:
        stmt = select(AlmacenModel).where(AlmacenModel.activo.is_(True))
        if self._tenant_id is not None:
            stmt = stmt.where(AlmacenModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(AlmacenModel.nombre.asc())
        m = (await self._session.execute(stmt)).scalars().first()
        return _almacen_to_entity(m) if m is not None else None
