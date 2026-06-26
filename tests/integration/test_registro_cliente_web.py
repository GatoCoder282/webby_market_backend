"""Registro y login de clientes web (cuenta global). Parte 3, Bloque C."""

from __future__ import annotations

from tests.integration.conftest import requires_db

pytestmark = requires_db


async def test_registro_publico_login_y_duplicado(client):  # noqa: ANN001
    r = await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "juan@x.com", "password": "password123", "nombre": "Juan"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["verificado"] is False
    assert body["tipo_declarado"] == "publico"

    # email duplicado → 409
    dup = await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "juan@x.com", "password": "password123"},
    )
    assert dup.status_code == 409

    # login OK
    login = await client.post(
        "/ecommerce/auth/login",
        json={"email": "juan@x.com", "password": "password123"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()
    assert "refresh_token" in login.json()

    # login con password incorrecta → 401
    mal = await client.post(
        "/ecommerce/auth/login",
        json={"email": "juan@x.com", "password": "incorrecta"},
    )
    assert mal.status_code == 401


async def test_registro_profesional_declara_tipo(client):  # noqa: ANN001
    r = await client.post(
        "/ecommerce/auth/register/professional",
        json={
            "email": "dra@x.com", "password": "password123", "nombre": "Dra. Ana",
            "datos_profesionales": {"titulo": "Cosmetóloga", "ci": "12345"},
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["tipo_declarado"] == "profesional"


async def test_password_debil_rechazada(client):  # noqa: ANN001
    r = await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "x@y.com", "password": "123"},
    )
    assert r.status_code == 422


async def test_refresh_web(client):  # noqa: ANN001
    await client.post(
        "/ecommerce/auth/register/public",
        json={"email": "ref@x.com", "password": "password123"},
    )
    login = await client.post(
        "/ecommerce/auth/login",
        json={"email": "ref@x.com", "password": "password123"},
    )
    refresh_token = login.json()["refresh_token"]
    r = await client.post(
        "/ecommerce/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert r.status_code == 200
    assert "access_token" in r.json()
