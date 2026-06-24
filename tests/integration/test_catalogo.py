"""Tests de integración del catálogo: validación + RBAC (rutas /catalogo/...)."""

from __future__ import annotations

from tests.integration.conftest import requires_db


async def _login(client, seed_tenant, slug="cat-a", email="a@cat.com", rol="admin"):  # noqa: ANN001
    await seed_tenant(slug, email, "password123", rol=rol)
    resp = await client.post(
        "/auth/login",
        json={"tenant_slug": slug, "email": email, "password": "password123"},
    )
    return resp.json()["access_token"]


@requires_db
async def test_crear_producto_nombre_vacio_422(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login(client, seed_tenant)
    resp = await client.post(
        "/catalogo/productos",
        json={"sku": "AAA1", "nombre": ""},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@requires_db
async def test_crear_producto_ok_y_buscar(client, seed_tenant) -> None:  # noqa: ANN001
    token = await _login(client, seed_tenant)
    headers = {"Authorization": f"Bearer {token}"}

    crear = await client.post(
        "/catalogo/productos",
        json={"sku": "SKU-OK", "nombre": "  Crema Facial  "},
        headers=headers,
    )
    assert crear.status_code == 201, crear.text
    body = crear.json()
    assert body["nombre"] == "Crema Facial"
    assert body["slug"] == "crema-facial"

    # Listado público por header de tenant.
    listado = await client.get(
        "/catalogo/productos", headers={"X-Tenant-Slug": "cat-a"}
    )
    assert listado.status_code == 200
    assert len(listado.json()) == 1


@requires_db
async def test_vendedor_puede_crear_producto_pero_no_categoria(
    client, seed_tenant
) -> None:  # noqa: ANN001
    token = await _login(client, seed_tenant, slug="cat-v", email="v@cat.com", rol="vendedor")
    headers = {"Authorization": f"Bearer {token}"}

    # crear producto: require_staff → vendedor SÍ puede
    prod = await client.post(
        "/catalogo/productos", json={"sku": "V1", "nombre": "Prod V"}, headers=headers
    )
    assert prod.status_code == 201

    # crear categoría: require_admin → vendedor NO puede
    cat = await client.post(
        "/catalogo/categorias", json={"nombre": "Corporal"}, headers=headers
    )
    assert cat.status_code == 403
