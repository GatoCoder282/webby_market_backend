"""Tests de integración del flujo de autenticación (endpoint real + DB real)."""

from __future__ import annotations

from tests.integration.conftest import requires_db


@requires_db
async def test_login_devuelve_tokens(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("tenant-login", "admin@a.com", "password123")
    resp = await client.post(
        "/auth/login",
        json={
            "tenant_slug": "tenant-login",
            "email": "admin@a.com",
            "password": "password123",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


@requires_db
async def test_me_devuelve_roles_con_token(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("tenant-me", "admin@b.com", "password123")
    login = await client.post(
        "/auth/login",
        json={
            "tenant_slug": "tenant-me",
            "email": "admin@b.com",
            "password": "password123",
        },
    )
    token = login.json()["access_token"]

    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["roles"] == ["admin"]


@requires_db
async def test_login_password_incorrecta_401(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("tenant-bad", "admin@c.com", "password123")
    resp = await client.post(
        "/auth/login",
        json={
            "tenant_slug": "tenant-bad",
            "email": "admin@c.com",
            "password": "incorrecta",
        },
    )
    assert resp.status_code == 401


@requires_db
async def test_me_sin_token_401(client) -> None:  # noqa: ANN001
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


@requires_db
async def test_cambiar_password_igual_a_la_actual_falla(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("tenant-cp", "admin@cp.com", "password123")
    token = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "tenant-cp", "email": "admin@cp.com", "password": "password123"},
        )
    ).json()["access_token"]

    resp = await client.post(
        "/auth/cambiar-password",
        json={"password_actual": "password123", "password_nuevo": "password123"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@requires_db
async def test_logout_revoca_refresh_pero_access_sigue_vivo(client, seed_tenant) -> None:  # noqa: ANN001
    """Documenta el comportamiento de auth stateless: logout revoca el refresh
    (no se puede renovar), pero el access token sigue válido hasta expirar."""
    await seed_tenant("tenant-lo", "admin@lo.com", "password123")
    login = (
        await client.post(
            "/auth/login",
            json={"tenant_slug": "tenant-lo", "email": "admin@lo.com", "password": "password123"},
        )
    ).json()
    access, refresh = login["access_token"], login["refresh_token"]
    auth = {"Authorization": f"Bearer {access}"}

    # logout NO requiere body (usa el access token).
    assert (await client.post("/auth/logout", headers=auth)).status_code == 204

    # El refresh quedó revocado → no se puede renovar.
    reuse = await client.post(
        "/auth/refresh",
        json={"tenant_slug": "tenant-lo", "refresh_token": refresh},
    )
    assert reuse.status_code == 401

    # Pero el access token (JWT stateless) sigue siendo válido hasta expirar.
    assert (await client.get("/auth/me", headers=auth)).status_code == 200


@requires_db
async def test_refresh_rota_y_revoca_anterior(client, seed_tenant) -> None:  # noqa: ANN001
    await seed_tenant("tenant-rf", "admin@d.com", "password123")
    login = await client.post(
        "/auth/login",
        json={
            "tenant_slug": "tenant-rf",
            "email": "admin@d.com",
            "password": "password123",
        },
    )
    refresh_viejo = login.json()["refresh_token"]

    rotado = await client.post(
        "/auth/refresh",
        json={"tenant_slug": "tenant-rf", "refresh_token": refresh_viejo},
    )
    assert rotado.status_code == 200
    assert rotado.json()["refresh_token"] != refresh_viejo

    # El refresh anterior quedó revocado.
    reuso = await client.post(
        "/auth/refresh",
        json={"tenant_slug": "tenant-rf", "refresh_token": refresh_viejo},
    )
    assert reuso.status_code == 401
