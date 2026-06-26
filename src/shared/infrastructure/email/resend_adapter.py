"""Adapter real de email transaccional sobre Resend (capa infrastructure).

Implementa el port EmailSender. El SDK de Resend es síncrono, así que el envío se
corre en un hilo (asyncio.to_thread) para no bloquear el event loop.

Docs: https://resend.com/docs/send-with-python
"""

from __future__ import annotations

import asyncio
import logging

import resend

from src.shared.application.ports.email_sender import EmailSender

logger = logging.getLogger("webby.email")


class ResendEmailAdapter(EmailSender):
    def __init__(self, *, api_key: str, from_email: str) -> None:
        resend.api_key = api_key
        self._from = from_email

    async def send(self, *, to: str, subject: str, html: str) -> None:
        params: resend.Emails.SendParams = {
            "from": self._from,
            "to": [to],
            "subject": subject,
            "html": html,
        }
        await asyncio.to_thread(resend.Emails.send, params)
        logger.info("[EMAIL Resend → %s] %s", to, subject)
