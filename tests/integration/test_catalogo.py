"""Tests de integración del catálogo (stub Parte 1): validación y RBAC."""

from __future__ import annotations

from tests.integration.conftest import requires_db


async def _login_admin(client, seed_tenant, slug="cat-a", email="a@cat.com"):  # noqa: ANN001
    await seed_tenant(slug, email, "password123")
    resp = await client.post(
        "/auth/login",
        json={"tenant_slug": slug, "email": email, "password": "password123"},
    )
    return resp.json()["access_token"]


@requires_db
async def test_crear_producto_nombre_vacio_422(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login_admin(client, seed_tenant)
    resp = await client.post(
        "/productos",
        json={"sku": "AAA1", "nombre": ""},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@requires_db
async def test_crear_producto_nombre_solo_espacios_422(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login_admin(client, seed_tenant)
    resp = await client.post(
        "/productos",
        json={"sku": "AAA2", "nombre": "   "},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@requires_db
async def test_crear_producto_ok_y_listar(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login_admin(client, seed_tenant)
    headers = {"Authorization": f"Bearer {token}"}

    crear = await client.post(
        "/productos",
        json={"sku": "SKU-OK", "nombre": "  Crema Facial  "},
        headers=headers,
    )
    assert crear.status_code == 201, crear.text
    body = crear.json()
    assert body["nombre"] == "Crema Facial"  # se recortan los espacios
    assert body["slug"] == "crema-facial"  # slug derivado del nombre

    listado = await client.get("/productos", headers=headers)
    assert listado.status_code == 200
    assert len(listado.json()) == 1
