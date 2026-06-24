"""Tests de integración del aislamiento multi-tenant (RLS de PostgreSQL + RBAC).

Verifican que un tenant NO puede leer ni escribir datos de otro, ni a nivel SQL
crudo (probando RLS directamente) ni vía la API.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db

_SET_TENANT = text("SELECT set_config('app.current_tenant', :t, true)")


@requires_db
async def test_rls_oculta_filas_de_otro_tenant(  # noqa: ANN001
    test_session_factory, seed_tenant
) -> None:
    tenant_a, admin_a = await seed_tenant("rls-a", "a@x.com", "password123")
    tenant_b, _ = await seed_tenant("rls-b", "b@x.com", "password123")

    async with test_session_factory() as session:
        # Contexto = B → no ve el usuario de A ni con su id explícito (lo oculta RLS).
        async with session.begin():
            await session.execute(_SET_TENANT, {"t": str(tenant_b.id)})
            count = (
                await session.execute(
                    text("SELECT count(*) FROM usuarios WHERE id = :id"),
                    {"id": str(admin_a.id)},
                )
            ).scalar()
            assert count == 0

        # Contexto = A → sí ve su propio usuario.
        async with session.begin():
            await session.execute(_SET_TENANT, {"t": str(tenant_a.id)})
            count = (
                await session.execute(
                    text("SELECT count(*) FROM usuarios WHERE id = :id"),
                    {"id": str(admin_a.id)},
                )
            ).scalar()
            assert count == 1


@requires_db
async def test_rls_with_check_bloquea_insert_de_otro_tenant(  # noqa: ANN001
    test_session_factory, seed_tenant
) -> None:
    tenant_a, _ = await seed_tenant("rls-c", "c@x.com", "password123")
    tenant_b, _ = await seed_tenant("rls-d", "d@x.com", "password123")

    async with test_session_factory() as session:
        # Insertar una fila con tenant_id de A mientras el contexto es B viola WITH CHECK.
        with pytest.raises(Exception):  # noqa: B017, PT011
            async with session.begin():
                await session.execute(_SET_TENANT, {"t": str(tenant_b.id)})
                await session.execute(
                    text(
                        "INSERT INTO roles (id, tenant_id, nombre, es_sistema, permisos) "
                        "VALUES (gen_random_uuid(), :a, 'intruso', false, '{}'::jsonb)"
                    ),
                    {"a": str(tenant_a.id)},
                )


@requires_db
async def test_api_productos_aislados_entre_tenants(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("api-a", "a@api.com", "password123")
    await seed_tenant("api-b", "b@api.com", "password123")

    token_a = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "api-a", "email": "a@api.com", "password": "password123"},
        )
    ).json()["access_token"]
    token_b = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "api-b", "email": "b@api.com", "password": "password123"},
        )
    ).json()["access_token"]

    crear = await client.post(
        "/productos",
        json={"sku": "SKU-1", "nombre": "Crema A"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert crear.status_code == 201, crear.text

    # B no ve el producto de A.
    lista_b = await client.get(
        "/productos", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert lista_b.status_code == 200
    assert lista_b.json() == []

    # A sí ve el suyo.
    lista_a = await client.get(
        "/productos", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert len(lista_a.json()) == 1


@requires_db
async def test_rbac_vendedor_no_puede_crear_producto(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("rbac-a", "vend@x.com", "password123", rol="vendedor")
    token = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "rbac-a", "email": "vend@x.com", "password": "password123"},
        )
    ).json()["access_token"]

    resp = await client.post(
        "/productos",
        json={"sku": "X", "nombre": "X"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
