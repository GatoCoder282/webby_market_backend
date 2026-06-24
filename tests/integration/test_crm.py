"""Tests de integración del CRM: código automático, import Excel y RLS."""

from __future__ import annotations

import io

from openpyxl import Workbook

from src.modules.crm.domain.entities import Cliente, formatear_codigo_cliente
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db


async def _login(client, seed_tenant, slug, email):  # noqa: ANN001
    await seed_tenant(slug, email, "password123")
    resp = await client.post(
        "/auth/login",
        json={"tenant_slug": slug, "email": email, "password": "password123"},
    )
    return resp.json()["access_token"]


@requires_db
async def test_crear_cliente_genera_codigo(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login(client, seed_tenant, "crm-a", "a@crm.com")
    resp = await client.post(
        "/crm/clientes",
        json={"nombre": "Ana", "tipo": "profesional", "email": "ana@x.com"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["codigo_cliente"].startswith("CLI-")


@requires_db
async def test_importar_clientes_excel(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login(client, seed_tenant, "crm-b", "b@crm.com")

    wb = Workbook()
    ws = wb.active
    ws.append(["nombre", "apellido", "email", "telefono", "tipo"])
    ws.append(["Juan", "Pérez", "juan@x.com", "777", "profesional"])
    ws.append(["María", "López", "maria@x.com", "888", "publico"])
    ws.append([None, None, None, None, None])  # fila inválida (sin nombre)
    buffer = io.BytesIO()
    wb.save(buffer)

    resp = await client.post(
        "/crm/clientes/importar-excel",
        files={
            "archivo": (
                "clientes.xlsx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["creados"] == 2
    assert len(body["fallidos"]) == 1


@requires_db
async def test_rls_clientes_aislados(test_session_factory, seed_tenant) -> None:  # noqa: ANN001
    tenant_a, _ = await seed_tenant("clr-a", "a@clr.com", "password123")
    tenant_b, _ = await seed_tenant("clr-b", "b@clr.com", "password123")

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant_a.id)
        cliente = Cliente(
            tenant_id=tenant_a.id, codigo_cliente=formatear_codigo_cliente(1),
            nombre="Cliente A",
        )
        await uow.clientes.add(cliente)
        await uow.commit()
        cliente_id = cliente.id

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant_b.id)
        assert await uow.clientes.get_by_id(cliente_id) is None

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant_a.id)
        assert await uow.clientes.get_by_id(cliente_id) is not None
