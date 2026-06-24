"""Repositorio SQLAlchemy del módulo inventario (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select

from src.modules.inventario.domain.entities import Inventario, MovimientoInventario
from src.modules.inventario.domain.ports import FiltrosMovimiento, InventarioRepository
from src.modules.inventario.infrastructure.models import (
    InventarioModel,
    MovimientoInventarioModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _inv(m: InventarioModel) -> Inventario:
    return Inventario(
        id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id,
        variante_id=m.variante_id, almacen_id=m.almacen_id,
        stock_actual=m.stock_actual, stock_reservado=m.stock_reservado,
        stock_minimo=m.stock_minimo, stock_maximo=m.stock_maximo,
    )


def _mov(m: MovimientoInventarioModel) -> MovimientoInventario:
    return MovimientoInventario(
        id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id,
        variante_id=m.variante_id, almacen_id=m.almacen_id, tipo=m.tipo,
        cantidad=m.cantidad, stock_anterior=m.stock_anterior, stock_nuevo=m.stock_nuevo,
        referencia_tipo=m.referencia_tipo, referencia_id=m.referencia_id,
        motivo=m.motivo, usuario_id=m.usuario_id, creado_en=m.creado_en,
    )


class InventarioRepositorySQLAlchemy(SQLAlchemyRepository, InventarioRepository):
    def _scope(self, stmt, model):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(model.tenant_id == self._tenant_id)
        return stmt

    async def get(
        self, producto_id: UUID, variante_id: UUID | None, almacen_id: UUID
    ) -> Inventario | None:
        cond = [
            InventarioModel.producto_id == producto_id,
            InventarioModel.almacen_id == almacen_id,
        ]
        if variante_id is None:
            cond.append(InventarioModel.variante_id.is_(None))
        else:
            cond.append(InventarioModel.variante_id == variante_id)
        stmt = self._scope(select(InventarioModel).where(*cond), InventarioModel)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _inv(m) if m is not None else None

    async def add(self, inventario: Inventario) -> None:
        self._session.add(InventarioModel(
            id=inventario.id, tenant_id=inventario.tenant_id,
            producto_id=inventario.producto_id, variante_id=inventario.variante_id,
            almacen_id=inventario.almacen_id, stock_actual=inventario.stock_actual,
            stock_reservado=inventario.stock_reservado,
            stock_minimo=inventario.stock_minimo, stock_maximo=inventario.stock_maximo,
        ))
        await self._session.flush()

    async def update(self, inventario: Inventario) -> None:
        await self._session.merge(InventarioModel(
            id=inventario.id, tenant_id=inventario.tenant_id,
            producto_id=inventario.producto_id, variante_id=inventario.variante_id,
            almacen_id=inventario.almacen_id, stock_actual=inventario.stock_actual,
            stock_reservado=inventario.stock_reservado,
            stock_minimo=inventario.stock_minimo, stock_maximo=inventario.stock_maximo,
        ))
        await self._session.flush()

    async def list_by_producto(self, producto_id: UUID) -> list[Inventario]:
        stmt = self._scope(
            select(InventarioModel).where(InventarioModel.producto_id == producto_id),
            InventarioModel,
        )
        return [_inv(m) for m in (await self._session.execute(stmt)).scalars()]

    async def list_stock_bajo(self) -> list[Inventario]:
        stmt = self._scope(
            select(InventarioModel).where(
                InventarioModel.stock_actual <= InventarioModel.stock_minimo
            ),
            InventarioModel,
        )
        return [_inv(m) for m in (await self._session.execute(stmt)).scalars()]

    async def add_movimiento(self, movimiento: MovimientoInventario) -> None:
        self._session.add(MovimientoInventarioModel(
            id=movimiento.id, tenant_id=movimiento.tenant_id,
            producto_id=movimiento.producto_id, variante_id=movimiento.variante_id,
            almacen_id=movimiento.almacen_id, tipo=movimiento.tipo,
            cantidad=movimiento.cantidad, stock_anterior=movimiento.stock_anterior,
            stock_nuevo=movimiento.stock_nuevo, referencia_tipo=movimiento.referencia_tipo,
            referencia_id=movimiento.referencia_id, motivo=movimiento.motivo,
            usuario_id=movimiento.usuario_id,
        ))
        await self._session.flush()

    async def list_movimientos(
        self, filtros: FiltrosMovimiento
    ) -> list[MovimientoInventario]:
        stmt = self._scope(select(MovimientoInventarioModel), MovimientoInventarioModel)
        if filtros.producto_id is not None:
            stmt = stmt.where(MovimientoInventarioModel.producto_id == filtros.producto_id)
        if filtros.tipo is not None:
            stmt = stmt.where(MovimientoInventarioModel.tipo == filtros.tipo)
        stmt = (
            stmt.order_by(MovimientoInventarioModel.creado_en.desc())
            .limit(filtros.limit)
            .offset(filtros.offset)
        )
        return [_mov(m) for m in (await self._session.execute(stmt)).scalars()]
