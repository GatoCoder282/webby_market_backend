"""Test de integración: Strategy de precios (cliente profesional vs público)."""

from __future__ import annotations

from decimal import Decimal

from src.modules.crm.domain.entities import Cliente, formatear_codigo_cliente
from src.modules.precios.application.use_cases import ObtenerPrecioParaClienteUseCase
from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.modules.precios.infrastructure.strategies import PrecioResolverSQL
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db


@requires_db
async def test_cliente_profesional_ve_precio_profesional(
    test_session_factory, seed_tenant, preparar
) -> None:  # noqa: ANN001
    tenant, _ = await seed_tenant("ps-a", "a@ps.com", "password123")
    info = await preparar(tenant.id, sku="P1", nombre="Prod", precio=100, stock=0)
    pid = info["producto_id"]

    # Crear lista profesional + precio + cliente profesional asignado.
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        prof = ListaDePrecios(tenant_id=tenant.id, nombre="Precio Profesional")
        await uow.precios.add_lista(prof)
        await uow.precios.upsert_precio(Precio(
            tenant_id=tenant.id, producto_id=pid, lista_precios_id=prof.id,
            precio=Decimal("80"),
        ))
        cliente = Cliente(
            tenant_id=tenant.id, codigo_cliente=formatear_codigo_cliente(1),
            nombre="Pro", tipo="profesional",
        )
        await uow.clientes.add(cliente)
        await uow.precios.asignar_lista_a_cliente(cliente.id, prof.id)
        await uow.commit()
        cliente_id = cliente.id

    uow = SqlAlchemyUnitOfWork(test_session_factory)
    uc = ObtenerPrecioParaClienteUseCase(uow, PrecioResolverSQL(uow))

    publico = await uc.execute(
        tenant_id=tenant.id, producto_id=pid, tipo_cliente="publico"
    )
    profesional = await uc.execute(
        tenant_id=tenant.id, producto_id=pid, tipo_cliente="profesional",
        cliente_id=cliente_id,
    )
    assert publico == Decimal("100")
    assert profesional == Decimal("80")
