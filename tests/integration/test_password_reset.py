"""Recuperación de contraseña del staff (Parte 3, B2).

Captura el email (override del EmailSender) para extraer el token y completar el flujo.
"""

from __future__ import annotations

import re

from src.shared.application.ports.email_sender import EmailSender
from src.shared.infrastructure.api.deps import get_email_sender
from tests.integration.conftest import requires_db

pytestmark = requires_db


class _CapturingEmail(EmailSender):
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, str]] = []

    async def send(self, *, to: str, subject: str, html: str) -> None:
        self.sent.append((to, subject, html))


async def test_flujo_completo_reset_password(client, seed_tenant):  # noqa: ANN001
    await seed_tenant("reset-bo", "admin@reset.bo", "password123")
    from src.main import app

    capt = _CapturingEmail()
    app.dependency_overrides[get_email_sender] = lambda: capt

    r = await client.post(
        "/auth/forgot-password",
        json={"tenant_slug": "reset-bo", "email": "admin@reset.bo"},
    )
    assert r.status_code == 204
    assert len(capt.sent) == 1
    token = re.search(r"token=([^&\"]+)", capt.sent[0][2]).group(1)

    r2 = await client.post(
        "/auth/reset-password",
        json={
            "tenant_slug": "reset-bo", "token": token, "password_nuevo": "NuevaPass456",
        },
    )
    assert r2.status_code == 204, r2.text

    # La nueva contraseña funciona; la vieja no.
    ok = await client.post(
        "/auth/login",
        json={"tenant_slug": "reset-bo", "email": "admin@reset.bo", "password": "NuevaPass456"},
    )
    assert ok.status_code == 200
    vieja = await client.post(
        "/auth/login",
        json={"tenant_slug": "reset-bo", "email": "admin@reset.bo", "password": "password123"},
    )
    assert vieja.status_code == 401

    # El token no se puede reutilizar.
    reuso = await client.post(
        "/auth/reset-password",
        json={"tenant_slug": "reset-bo", "token": token, "password_nuevo": "OtraMas789"},
    )
    assert reuso.status_code == 422


async def test_forgot_email_inexistente_responde_204(client, seed_tenant):  # noqa: ANN001
    await seed_tenant("reset2-bo", "admin@reset2.bo", "password123")
    r = await client.post(
        "/auth/forgot-password",
        json={"tenant_slug": "reset2-bo", "email": "noexiste@reset2.bo"},
    )
    assert r.status_code == 204  # no revela si el email existe


async def test_reset_token_invalido_422(client, seed_tenant):  # noqa: ANN001
    await seed_tenant("reset3-bo", "admin@reset3.bo", "password123")
    r = await client.post(
        "/auth/reset-password",
        json={"tenant_slug": "reset3-bo", "token": "basura", "password_nuevo": "NuevaPass456"},
    )
    assert r.status_code == 422
