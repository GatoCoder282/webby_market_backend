"""EmailSender de desarrollo: imprime el email en el log (capa infrastructure).

El adapter real de Resend se implementa en la Parte 3.
"""

from __future__ import annotations

import logging

from src.shared.application.ports.email_sender import EmailSender

logger = logging.getLogger("webby.email")


class ConsoleEmailSender(EmailSender):
    async def send(self, *, to: str, subject: str, html: str) -> None:
        logger.info("[EMAIL → %s] %s\n%s", to, subject, html)
