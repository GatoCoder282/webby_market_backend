"""Adapter Resend con mock del SDK (Parte 3, B2). Sin envíos reales."""

from __future__ import annotations

from unittest.mock import patch

from src.shared.infrastructure.email.resend_adapter import ResendEmailAdapter


async def test_send_arma_los_params_correctos():
    adapter = ResendEmailAdapter(api_key="k", from_email="WEBBY <no-reply@webby.bo>")
    with patch("resend.Emails.send", return_value={"id": "abc"}) as m:
        await adapter.send(to="cliente@x.com", subject="Hola", html="<b>hi</b>")
    m.assert_called_once()
    params = m.call_args.args[0]
    assert params["from"] == "WEBBY <no-reply@webby.bo>"
    assert params["to"] == ["cliente@x.com"]
    assert params["subject"] == "Hola"
    assert params["html"] == "<b>hi</b>"
