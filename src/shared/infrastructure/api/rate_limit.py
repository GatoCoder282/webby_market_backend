"""Rate limiting con slowapi (capa infrastructure).

Solo se activa en producción (`enabled=settings.is_production`); en dev/test el
decorador es un no-op, así los tests pueden loguear varias veces sin toparse el
límite. Se aplica a los endpoints de login (anti fuerza bruta).
"""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from src.config.settings import settings

limiter = Limiter(key_func=get_remote_address, enabled=settings.is_production)

# Límite estándar para endpoints de autenticación (login).
AUTH_RATE_LIMIT = "5/minute"
