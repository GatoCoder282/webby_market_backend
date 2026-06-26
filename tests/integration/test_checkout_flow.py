"""Flujo completo de checkout del storefront. Parte 3, Bloque C.

registro → login → agregar al carrito → checkout → pedido (canal=ecommerce).
"""

from __future__ import annotations

from decimal import Decimal

from tests.integration.conftest import requires_db

pytestmark = requires_db


async def _registrar_y_login(client, email: str) -> str:  # noqa: ANN001
    await client.post(
        "/ecommerce/auth/register/public",
        json={"email": email, "password": "password123", "nombre": "Cliente"},
    )
    login = await client.post(
        "/ecommerce/auth/login", json={"email": email, "password": "password123"}
    )
    return login.json()["access_token"]


async def test_checkout_genera_pedido_ecommerce(client, seed_tenant, preparar):  # noqa: ANN001
    tenant, _ = await seed_tenant("tienda-bo", "admin@tienda.bo", "password123")
    prep = await preparar(tenant.id, sku="SKU1", nombre="Crema", precio=100.0, stock=10)
    access = await _registrar_y_login(client, "cli@x.com")
    headers = {"Authorization": f"Bearer {access}", "X-Tenant-Slug": "tienda-bo"}

    # agregar al carrito
    add = await client.post(
        "/ecommerce/carrito/items", headers=headers,
        json={"producto_id": str(prep["producto_id"]), "cantidad": 2},
    )
    assert add.status_code == 201, add.text
    assert len(add.json()["items"]) == 1

    # checkout
    co = await client.post("/ecommerce/carrito/checkout", headers=headers)
    assert co.status_code == 200, co.text
    body = co.json()
    assert body["numero_pedido"].startswith("PED-")
    assert Decimal(body["total"]) == Decimal("200.00")  # 2 × 100

    # carrito quedó vacío
    cart = await client.get("/ecommerce/carrito", headers=headers)
    assert cart.json()["items"] == []

    # el pedido aparece en el historial del cliente
    peds = await client.get("/ecommerce/me/pedidos", headers=headers)
    assert peds.status_code == 200
    assert len(peds.json()) == 1
    assert peds.json()[0]["numero_pedido"] == body["numero_pedido"]


async def test_checkout_carrito_vacio_falla(client, seed_tenant):  # noqa: ANN001
    await seed_tenant("vacia-bo", "admin@vacia.bo", "password123")
    access = await _registrar_y_login(client, "vacio@x.com")
    headers = {"Authorization": f"Bearer {access}", "X-Tenant-Slug": "vacia-bo"}
    co = await client.post("/ecommerce/carrito/checkout", headers=headers)
    assert co.status_code == 422  # carrito vacío


async def test_agregar_item_sin_stock_falla(client, seed_tenant, preparar):  # noqa: ANN001
    tenant, _ = await seed_tenant("stock-bo", "admin@stock.bo", "password123")
    prep = await preparar(tenant.id, sku="SKU2", nombre="Sérum", precio=50.0, stock=1)
    access = await _registrar_y_login(client, "stock@x.com")
    headers = {"Authorization": f"Bearer {access}", "X-Tenant-Slug": "stock-bo"}
    r = await client.post(
        "/ecommerce/carrito/items", headers=headers,
        json={"producto_id": str(prep["producto_id"]), "cantidad": 5},
    )
    assert r.status_code == 409  # StockInsuficienteError
