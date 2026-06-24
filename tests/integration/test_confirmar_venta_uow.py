"""Test de integración MÁS IMPORTANTE: ConfirmarVenta como Unit of Work atómico."""

from __future__ import annotations

import pytest

from src.modules.inventario.application.services import InventarioService
from src.modules.inventario.domain.entities import StockInsuficienteError
from src.modules.inventario.domain.ports import FiltrosMovimiento
from src.modules.pedidos.application.dtos import ItemPedidoInput
from src.modules.pedidos.application.use_cases import (
    ConfirmarVentaUseCase,
    CrearPedidoUseCase,
)
from src.modules.precios.infrastructure.strategies import PrecioResolverSQL
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db


def _crear_pedido_uc(factory):  # noqa: ANN001
    uow = SqlAlchemyUnitOfWork(factory)
    return CrearPedidoUseCase(uow, PrecioResolverSQL(uow), InventarioService())


@requires_db
async def test_confirmar_venta_descuenta_stock_y_registra_movimiento(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    tenant, _ = await seed_tenant("cv-a", "a@cv.com", "password123")
    info = await preparar(tenant.id, sku="P1", nombre="Prod", precio=100, stock=10)
    pid = info["producto_id"]

    crear = _crear_pedido_uc(test_session_factory)
    dto = await crear.execute(
        tenant_id=tenant.id, canal="ecommerce",
        items=[ItemPedidoInput(producto_id=pid, cantidad=3)],
    )
    pedido_id = dto.pedido.id

    confirmar = ConfirmarVentaUseCase(
        SqlAlchemyUnitOfWork(test_session_factory), InventarioService()
    )
    detalle = await confirmar.execute(tenant_id=tenant.id, pedido_id=pedido_id)
    assert detalle.pedido.estado == "confirmado"

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        inv = (await uow.inventario.list_by_producto(pid))[0]
        assert inv.stock_actual == 7
        assert inv.stock_reservado == 0
        movimientos = await uow.inventario.list_movimientos(
            FiltrosMovimiento(producto_id=pid)
        )
        assert any(m.tipo == "salida" for m in movimientos)


@requires_db
async def test_confirmar_venta_ya_confirmado_falla(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    tenant, _ = await seed_tenant("cv-c", "c@cv.com", "password123")
    info = await preparar(tenant.id, sku="P1", nombre="Prod", precio=100, stock=10)
    crear = _crear_pedido_uc(test_session_factory)
    dto = await crear.execute(
        tenant_id=tenant.id, canal="ecommerce",
        items=[ItemPedidoInput(producto_id=info["producto_id"], cantidad=1)],
    )
    confirmar = ConfirmarVentaUseCase(
        SqlAlchemyUnitOfWork(test_session_factory), InventarioService()
    )
    await confirmar.execute(tenant_id=tenant.id, pedido_id=dto.pedido.id)
    # segunda confirmación → error
    from src.modules.pedidos.domain.entities import PedidoYaConfirmadoError

    with pytest.raises(PedidoYaConfirmadoError):
        await ConfirmarVentaUseCase(
            SqlAlchemyUnitOfWork(test_session_factory), InventarioService()
        ).execute(tenant_id=tenant.id, pedido_id=dto.pedido.id)


@requires_db
async def test_confirmar_venta_rollback_si_un_item_falla(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    """Atomicidad: si la salida de un ítem falla, NADA cambia (estado ni stock)."""
    tenant, _ = await seed_tenant("cv-b", "b@cv.com", "password123")
    a = await preparar(tenant.id, sku="A", nombre="A", precio=10, stock=5)
    b = await preparar(tenant.id, sku="B", nombre="B", precio=10, stock=5)

    crear = _crear_pedido_uc(test_session_factory)
    dto = await crear.execute(
        tenant_id=tenant.id, canal="ecommerce",
        items=[
            ItemPedidoInput(producto_id=a["producto_id"], cantidad=2),
            ItemPedidoInput(producto_id=b["producto_id"], cantidad=2),
        ],
    )
    pedido_id = dto.pedido.id

    # Sabotaje: dejar el stock_actual de B en 0 (reservado 2 > actual 0).
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        inv_b = (await uow.inventario.list_by_producto(b["producto_id"]))[0]
        inv_b.stock_actual = 0
        await uow.inventario.update(inv_b)
        await uow.commit()

    confirmar = ConfirmarVentaUseCase(
        SqlAlchemyUnitOfWork(test_session_factory), InventarioService()
    )
    with pytest.raises(StockInsuficienteError):
        await confirmar.execute(tenant_id=tenant.id, pedido_id=pedido_id)

    # Rollback total: pedido sigue 'nuevo' y el stock de A no se tocó.
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        pedido = await uow.pedidos.get_by_id(pedido_id)
        assert pedido.estado == "nuevo"
        inv_a = (await uow.inventario.list_by_producto(a["producto_id"]))[0]
        assert inv_a.stock_actual == 5
