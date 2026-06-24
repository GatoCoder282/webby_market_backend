"""Test de integración: no se puede crear un pedido con más stock del disponible."""

from __future__ import annotations

import pytest

from src.modules.inventario.application.services import InventarioService
from src.modules.inventario.domain.entities import StockInsuficienteError
from src.modules.pedidos.application.dtos import ItemPedidoInput
from src.modules.pedidos.application.use_cases import CrearPedidoUseCase
from src.modules.precios.infrastructure.strategies import PrecioResolverSQL
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db


@requires_db
async def test_crear_pedido_sin_stock_suficiente_falla(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    tenant, _ = await seed_tenant("si-a", "a@si.com", "password123")
    info = await preparar(tenant.id, sku="P", nombre="P", precio=10, stock=2)

    uow = SqlAlchemyUnitOfWork(test_session_factory)
    crear = CrearPedidoUseCase(uow, PrecioResolverSQL(uow), InventarioService())
    with pytest.raises(StockInsuficienteError):
        await crear.execute(
            tenant_id=tenant.id, canal="ecommerce",
            items=[ItemPedidoInput(producto_id=info["producto_id"], cantidad=5)],
        )

    # El pedido no debe haberse persistido (rollback).
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow2:
        await uow2.set_tenant(tenant.id)
        from src.modules.pedidos.domain.ports import FiltrosPedido

        assert await uow2.pedidos.listar(FiltrosPedido()) == []
