"""Aislamiento multi-tenant del e-commerce con cuenta global. Parte 3, Bloque C.

Una misma cuenta global puede comprar en dos tenants distintos sin que los datos
(pedidos/clientes) se crucen.
"""

from __future__ import annotations

from tests.integration.conftest import requires_db

pytestmark = requires_db


async def test_cuenta_global_compra_en_dos_tenants_sin_cruce(client, seed_tenant, preparar):  # noqa: ANN001
    t1, _ = await seed_tenant("tienda1-bo", "a@t1.bo", "password123")
    t2, _ = await seed_tenant("tienda2-bo", "a@t2.bo", "password123")
    p1 = await preparar(t1.id, sku="A1", nombre="Prod1", precio=50.0, stock=5)
    await preparar(t2.id, sku="B1", nombre="Prod2", precio=70.0, stock=5)

    await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "glob@x.com", "password": "password123"},
    )
    login = await client.post(
        "/ecommerce/auth/login",
        json={"email": "glob@x.com", "password": "password123"},
    )
    access = login.json()["access_token"]

    # Compra SOLO en tienda1.
    h1 = {"Authorization": f"Bearer {access}", "X-Tenant-Slug": "tienda1-bo"}
    await client.post(
        "/ecommerce/carrito/items", headers=h1,
        json={"producto_id": str(p1["producto_id"]), "cantidad": 1},
    )
    co = await client.post("/ecommerce/carrito/checkout", headers=h1)
    assert co.status_code == 200, co.text

    # En tienda1 ve su pedido; en tienda2 (misma cuenta global) no ve nada.
    peds1 = await client.get("/ecommerce/me/pedidos", headers=h1)
    assert len(peds1.json()) == 1

    h2 = {"Authorization": f"Bearer {access}", "X-Tenant-Slug": "tienda2-bo"}
    peds2 = await client.get("/ecommerce/me/pedidos", headers=h2)
    assert peds2.json() == []

    # El carrito tampoco se cruza entre tiendas.
    cart2 = await client.get("/ecommerce/carrito", headers=h2)
    assert cart2.json()["items"] == []


async def test_tenant_inexistente_404(client):  # noqa: ANN001
    await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "z@x.com", "password": "password123"},
    )
    login = await client.post(
        "/ecommerce/auth/login", json={"email": "z@x.com", "password": "password123"}
    )
    access = login.json()["access_token"]
    r = await client.get(
        "/ecommerce/carrito",
        headers={"Authorization": f"Bearer {access}", "X-Tenant-Slug": "no-existe"},
    )
    assert r.status_code == 404
