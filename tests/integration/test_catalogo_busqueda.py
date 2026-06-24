"""Test de integración: búsqueda full-text del catálogo (tsvector/GIN)."""

from __future__ import annotations

from tests.integration.conftest import requires_db


@requires_db
async def test_busqueda_fulltext_retorna_relevantes(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("bus-a", "a@bus.com", "password123")
    token = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "bus-a", "email": "a@bus.com", "password": "password123"},
        )
    ).json()["access_token"]
    auth = {"Authorization": f"Bearer {token}"}

    await client.post(
        "/catalogo/productos",
        json={
            "sku": "CR1", "nombre": "Crema hidratante facial",
            "descripcion": "hidratación profunda para piel seca",
        },
        headers=auth,
    )
    await client.post(
        "/catalogo/productos",
        json={"sku": "AP1", "nombre": "Aparato de radiofrecuencia"},
        headers=auth,
    )

    resp = await client.get(
        "/catalogo/productos",
        params={"q": "hidratación"},
        headers={"X-Tenant-Slug": "bus-a"},
    )
    assert resp.status_code == 200, resp.text
    nombres = [p["nombre"] for p in resp.json()]
    assert any("Crema" in n for n in nombres)
    assert all("Aparato" not in n for n in nombres)
