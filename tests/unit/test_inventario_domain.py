"""Tests unitarios de inventario: InventarioService + reglas de stock (sin DB)."""

from __future__ import annotations

from uuid import uuid4

import pytest

from src.modules.inventario.application.services import InventarioService
from src.modules.inventario.domain.entities import StockInsuficienteError


class FakeInventarioRepo:
    def __init__(self) -> None:
        self._inv: dict = {}
        self.movimientos: list = []

    async def get(self, producto_id, variante_id, almacen_id):  # noqa: ANN001
        return self._inv.get((producto_id, variante_id, almacen_id))

    async def add(self, inventario):  # noqa: ANN001
        self._inv[(inventario.producto_id, inventario.variante_id, inventario.almacen_id)] = inventario

    async def update(self, inventario):  # noqa: ANN001
        self._inv[(inventario.producto_id, inventario.variante_id, inventario.almacen_id)] = inventario

    async def add_movimiento(self, movimiento):  # noqa: ANN001
        self.movimientos.append(movimiento)


class FakeUoW:
    def __init__(self) -> None:
        self.inventario = FakeInventarioRepo()


def _ctx():
    return uuid4(), uuid4(), uuid4()  # tenant, producto, almacen


async def test_reservar_sin_stock_lanza_error() -> None:
    service = InventarioService()
    uow = FakeUoW()
    tid, pid, aid = _ctx()
    with pytest.raises(StockInsuficienteError):
        await service.reservar(
            uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=5
        )


async def test_confirmar_salida_descuenta_stock_y_registra_movimiento() -> None:
    service = InventarioService()
    uow = FakeUoW()
    tid, pid, aid = _ctx()
    await service.entrada(uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=10)
    inv = await service.confirmar_salida(
        uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=3
    )
    assert inv.stock_actual == 7
    tipos = [m.tipo for m in uow.inventario.movimientos]
    assert "entrada" in tipos and "salida" in tipos


async def test_ajuste_negativo_que_deja_stock_negativo_falla() -> None:
    service = InventarioService()
    uow = FakeUoW()
    tid, pid, aid = _ctx()
    await service.entrada(uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=2)
    with pytest.raises(StockInsuficienteError):
        await service.ajustar(
            uow, tenant_id=tid, producto_id=pid, almacen_id=aid, delta=-5, motivo="x"
        )


async def test_reservar_y_confirmar_consume_reserva() -> None:
    service = InventarioService()
    uow = FakeUoW()
    tid, pid, aid = _ctx()
    await service.entrada(uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=10)
    await service.reservar(uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=4)
    inv = await uow.inventario.get(pid, None, aid)
    assert inv.disponible == 6
    await service.confirmar_salida(
        uow, tenant_id=tid, producto_id=pid, almacen_id=aid, cantidad=4
    )
    inv = await uow.inventario.get(pid, None, aid)
    assert inv.stock_actual == 6
    assert inv.stock_reservado == 0
