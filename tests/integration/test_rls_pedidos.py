"""Test de integración: aislamiento RLS de pedidos entre tenants."""

from __future__ import annotations

from src.modules.inventario.application.services import InventarioService
from src.modules.pedidos.application.dtos import ItemPedidoInput
from src.modules.pedidos.application.use_cases import CrearPedidoUseCase
from src.modules.pedidos.domain.ports import FiltrosPedido
from src.modules.precios.infrastructure.strategies import PrecioResolverSQL
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db


@requires_db
async def test_pedido_no_visible_desde_otro_tenant(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    tenant_a, _ = await seed_tenant("rp-a", "a@rp.com", "password123")
    tenant_b, _ = await seed_tenant("rp-b", "b@rp.com", "password123")
    info = await preparar(tenant_a.id, sku="P", nombre="P", precio=10, stock=10)

    uow = SqlAlchemyUnitOfWork(test_session_factory)
    crear = CrearPedidoUseCase(uow, PrecioResolverSQL(uow), InventarioService())
    dto = await crear.execute(
        tenant_id=tenant_a.id, canal="ecommerce",
        items=[ItemPedidoInput(producto_id=info["producto_id"], cantidad=1)],
    )
    pedido_id = dto.pedido.id

    # Contexto B → no ve el pedido de A.
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow_b:
        await uow_b.set_tenant(tenant_b.id)
        assert await uow_b.pedidos.get_by_id(pedido_id) is None
        assert await uow_b.pedidos.listar(FiltrosPedido()) == []

    # Contexto A → sí lo ve.
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow_a:
        await uow_a.set_tenant(tenant_a.id)
        assert await uow_a.pedidos.get_by_id(pedido_id) is not None
