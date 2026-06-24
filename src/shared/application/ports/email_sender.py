"""Port: envío de email transaccional (capa application).

Implementación de consola en dev; adapter de Resend en Parte 3.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class EmailSender(ABC):
    @abstractmethod
    async def send(self, *, to: str, subject: str, html: str) -> None: ...
