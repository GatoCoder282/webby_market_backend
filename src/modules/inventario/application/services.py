"""Servicio de inventario (capa application).

Operaciones de stock que se ejecutan DENTRO de una transacción ya abierta (no
hacen commit). Las usan tanto los use cases standalone de inventario como el
módulo pedidos (ConfirmarVenta / CancelarPedido) para garantizar atomicidad.

Regla central: todo cambio de stock genera un MovimientoInventario en la misma
transacción. `stock_actual` nunca puede quedar negativo.
"""

from __future__ import annotations

from uuid import UUID

from src.modules.inventario.application.unit_of_work import InventarioUnitOfWork
from src.modules.inventario.domain.entities import (
    Inventario,
    MovimientoInventario,
    StockInsuficienteError,
)


class InventarioService:
    async def _ensure(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        variante_id: UUID | None,
        almacen_id: UUID,
    ) -> Inventario:
        inv = await uow.inventario.get(producto_id, variante_id, almacen_id)
        if inv is None:
            inv = Inventario(
                tenant_id=tenant_id, producto_id=producto_id,
                variante_id=variante_id, almacen_id=almacen_id,
            )
            await uow.inventario.add(inv)
        return inv

    async def _movimiento(
        self,
        uow: InventarioUnitOfWork,
        inv: Inventario,
        *,
        tipo: str,
        cantidad: int,
        stock_anterior: int,
        stock_nuevo: int,
        usuario_id: UUID | None,
        motivo: str | None,
        referencia_tipo: str | None,
        referencia_id: UUID | None,
    ) -> None:
        await uow.inventario.add_movimiento(MovimientoInventario(
            tenant_id=inv.tenant_id, producto_id=inv.producto_id,
            variante_id=inv.variante_id, almacen_id=inv.almacen_id, tipo=tipo,
            cantidad=cantidad, stock_anterior=stock_anterior, stock_nuevo=stock_nuevo,
            usuario_id=usuario_id, motivo=motivo,
            referencia_tipo=referencia_tipo, referencia_id=referencia_id,
        ))

    async def entrada(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        almacen_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        usuario_id: UUID | None = None,
        motivo: str | None = None,
    ) -> Inventario:
        inv = await self._ensure(
            uow, tenant_id=tenant_id, producto_id=producto_id,
            variante_id=variante_id, almacen_id=almacen_id,
        )
        anterior = inv.stock_actual
        inv.stock_actual = anterior + cantidad
        await uow.inventario.update(inv)
        await self._movimiento(
            uow, inv, tipo="entrada", cantidad=cantidad, stock_anterior=anterior,
            stock_nuevo=inv.stock_actual, usuario_id=usuario_id,
            motivo=motivo, referencia_tipo="ajuste_manual", referencia_id=None,
        )
        return inv

    async def ajustar(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        almacen_id: UUID,
        delta: int,
        variante_id: UUID | None = None,
        usuario_id: UUID | None = None,
        motivo: str | None = None,
    ) -> Inventario:
        inv = await self._ensure(
            uow, tenant_id=tenant_id, producto_id=producto_id,
            variante_id=variante_id, almacen_id=almacen_id,
        )
        anterior = inv.stock_actual
        nuevo = anterior + delta
        if nuevo < 0:
            raise StockInsuficienteError(
                f"El ajuste dejaría el stock negativo (actual {anterior}, ajuste {delta})."
            )
        inv.stock_actual = nuevo
        await uow.inventario.update(inv)
        await self._movimiento(
            uow, inv, tipo="ajuste", cantidad=delta, stock_anterior=anterior,
            stock_nuevo=nuevo, usuario_id=usuario_id, motivo=motivo,
            referencia_tipo="ajuste_manual", referencia_id=None,
        )
        return inv

    async def reservar(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        almacen_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        referencia_id: UUID | None = None,
    ) -> Inventario:
        inv = await self._ensure(
            uow, tenant_id=tenant_id, producto_id=producto_id,
            variante_id=variante_id, almacen_id=almacen_id,
        )
        if inv.disponible < cantidad:
            raise StockInsuficienteError(
                f"Stock insuficiente para el producto {producto_id} "
                f"(disponible {inv.disponible}, solicitado {cantidad})."
            )
        inv.stock_reservado += cantidad
        await uow.inventario.update(inv)
        await self._movimiento(
            uow, inv, tipo="reserva", cantidad=cantidad,
            stock_anterior=inv.stock_actual, stock_nuevo=inv.stock_actual,
            usuario_id=None, motivo=None, referencia_tipo="pedido",
            referencia_id=referencia_id,
        )
        return inv

    async def liberar(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        almacen_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        referencia_id: UUID | None = None,
    ) -> Inventario:
        inv = await self._ensure(
            uow, tenant_id=tenant_id, producto_id=producto_id,
            variante_id=variante_id, almacen_id=almacen_id,
        )
        inv.stock_reservado = max(0, inv.stock_reservado - cantidad)
        await uow.inventario.update(inv)
        await self._movimiento(
            uow, inv, tipo="liberacion", cantidad=cantidad,
            stock_anterior=inv.stock_actual, stock_nuevo=inv.stock_actual,
            usuario_id=None, motivo=None, referencia_tipo="pedido",
            referencia_id=referencia_id,
        )
        return inv

    async def confirmar_salida(
        self,
        uow: InventarioUnitOfWork,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        almacen_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        usuario_id: UUID | None = None,
        referencia_id: UUID | None = None,
    ) -> Inventario:
        inv = await self._ensure(
            uow, tenant_id=tenant_id, producto_id=producto_id,
            variante_id=variante_id, almacen_id=almacen_id,
        )
        if inv.stock_actual < cantidad:
            raise StockInsuficienteError(
                f"Stock insuficiente para confirmar la salida del producto {producto_id} "
                f"(actual {inv.stock_actual}, solicitado {cantidad})."
            )
        anterior = inv.stock_actual
        inv.stock_actual = anterior - cantidad
        inv.stock_reservado = max(0, inv.stock_reservado - cantidad)
        await uow.inventario.update(inv)
        await self._movimiento(
            uow, inv, tipo="salida", cantidad=cantidad, stock_anterior=anterior,
            stock_nuevo=inv.stock_actual, usuario_id=usuario_id, motivo=None,
            referencia_tipo="venta", referencia_id=referencia_id,
        )
        return inv
