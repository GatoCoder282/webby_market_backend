"""Repositorio SQLAlchemy del módulo pedidos (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, update as sa_update

from src.modules.pedidos.domain.entities import (
    Pedido,
    PedidoEstadoHistorial,
    PedidoItem,
)
from src.modules.pedidos.domain.ports import FiltrosPedido, PedidoRepository
from src.modules.pedidos.infrastructure.models import (
    EcommerceConfigModel,
    PedidoEstadoHistorialModel,
    PedidoItemModel,
    PedidoModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _pedido(m: PedidoModel) -> Pedido:
    return Pedido(
        id=m.id, tenant_id=m.tenant_id, numero_pedido=m.numero_pedido, canal=m.canal,
        estado=m.estado, cliente_id=m.cliente_id, sucursal_id=m.sucursal_id,
        lista_precios_id=m.lista_precios_id, subtotal=m.subtotal,
        descuento_total=m.descuento_total, total=m.total, moneda=m.moneda,
        notas_cliente=m.notas_cliente, notas_internas=m.notas_internas,
        usuario_vendedor_id=m.usuario_vendedor_id, creado_en=m.creado_en,
    )


def _item(m: PedidoItemModel) -> PedidoItem:
    return PedidoItem(
        id=m.id, tenant_id=m.tenant_id, pedido_id=m.pedido_id, producto_id=m.producto_id,
        variante_id=m.variante_id, nombre_snapshot=m.nombre_snapshot,
        precio_snapshot=m.precio_snapshot, cantidad=m.cantidad, descuento=m.descuento,
        subtotal=m.subtotal,
    )


class PedidoRepositorySQLAlchemy(SQLAlchemyRepository, PedidoRepository):
    def _scope(self, stmt, model):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(model.tenant_id == self._tenant_id)
        return stmt

    async def add(self, pedido: Pedido) -> None:
        self._session.add(PedidoModel(
            id=pedido.id, tenant_id=pedido.tenant_id, numero_pedido=pedido.numero_pedido,
            cliente_id=pedido.cliente_id, sucursal_id=pedido.sucursal_id,
            canal=pedido.canal, estado=pedido.estado,
            lista_precios_id=pedido.lista_precios_id, subtotal=pedido.subtotal,
            descuento_total=pedido.descuento_total, total=pedido.total,
            moneda=pedido.moneda, notas_cliente=pedido.notas_cliente,
            notas_internas=pedido.notas_internas,
            usuario_vendedor_id=pedido.usuario_vendedor_id,
        ))
        await self._session.flush()

    async def add_item(self, item: PedidoItem) -> None:
        self._session.add(PedidoItemModel(
            id=item.id, tenant_id=item.tenant_id, pedido_id=item.pedido_id,
            producto_id=item.producto_id, variante_id=item.variante_id,
            nombre_snapshot=item.nombre_snapshot, precio_snapshot=item.precio_snapshot,
            cantidad=item.cantidad, descuento=item.descuento, subtotal=item.subtotal,
        ))
        await self._session.flush()

    async def get_by_id(self, pedido_id: UUID) -> Pedido | None:
        stmt = self._scope(
            select(PedidoModel).where(PedidoModel.id == pedido_id), PedidoModel
        )
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _pedido(m) if m is not None else None

    async def list_items(self, pedido_id: UUID) -> list[PedidoItem]:
        stmt = self._scope(
            select(PedidoItemModel).where(PedidoItemModel.pedido_id == pedido_id),
            PedidoItemModel,
        )
        return [_item(m) for m in (await self._session.execute(stmt)).scalars()]

    async def update(self, pedido: Pedido) -> None:
        # UPDATE explícito de los campos mutables: NO toca creado_en (inmutable,
        # lo fija el server_default en el insert).
        stmt = self._scope(
            sa_update(PedidoModel).where(PedidoModel.id == pedido.id), PedidoModel
        ).values(
            cliente_id=pedido.cliente_id, sucursal_id=pedido.sucursal_id,
            canal=pedido.canal, estado=pedido.estado,
            lista_precios_id=pedido.lista_precios_id, subtotal=pedido.subtotal,
            descuento_total=pedido.descuento_total, total=pedido.total,
            moneda=pedido.moneda, notas_cliente=pedido.notas_cliente,
            notas_internas=pedido.notas_internas,
            usuario_vendedor_id=pedido.usuario_vendedor_id,
        )
        await self._session.execute(stmt)

    async def add_historial(self, historial: PedidoEstadoHistorial) -> None:
        self._session.add(PedidoEstadoHistorialModel(
            id=historial.id, tenant_id=historial.tenant_id, pedido_id=historial.pedido_id,
            estado_anterior=historial.estado_anterior, estado_nuevo=historial.estado_nuevo,
            usuario_id=historial.usuario_id, notas=historial.notas,
        ))
        await self._session.flush()

    async def listar(self, filtros: FiltrosPedido) -> list[Pedido]:
        stmt = self._scope(select(PedidoModel), PedidoModel)
        if filtros.canal is not None:
            stmt = stmt.where(PedidoModel.canal == filtros.canal)
        if filtros.estado is not None:
            stmt = stmt.where(PedidoModel.estado == filtros.estado)
        if filtros.cliente_id is not None:
            stmt = stmt.where(PedidoModel.cliente_id == filtros.cliente_id)
        if filtros.vendedor_id is not None:
            stmt = stmt.where(PedidoModel.usuario_vendedor_id == filtros.vendedor_id)
        stmt = (
            stmt.order_by(PedidoModel.creado_en.desc())
            .limit(filtros.limit)
            .offset(filtros.offset)
        )
        return [_pedido(m) for m in (await self._session.execute(stmt)).scalars()]

    async def proximo_numero(self, anio: int) -> int:
        prefijo = f"PED-{anio}-"
        stmt = self._scope(
            select(PedidoModel.numero_pedido).where(
                PedidoModel.numero_pedido.like(f"{prefijo}%")
            ),
            PedidoModel,
        )
        numeros = (await self._session.execute(stmt)).scalars().all()
        maximo = 0
        for numero in numeros:
            sufijo = numero.rsplit("-", 1)[-1]
            if sufijo.isdigit():
                maximo = max(maximo, int(sufijo))
        return maximo + 1

    async def get_whatsapp_numero(self) -> str | None:
        stmt = self._scope(
            select(EcommerceConfigModel.whatsapp_numero), EcommerceConfigModel
        )
        return (await self._session.execute(stmt)).scalars().first()
