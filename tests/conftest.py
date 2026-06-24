"""Configuración global de tests.

Define valores por defecto de entorno ANTES de importar `src.config.settings`,
para que la configuración cargue aunque no exista .env. Los tests de integración
usan TEST_DATABASE_URL (ver tests/integration/conftest.py).
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Cargar el .env del proyecto al entorno del proceso ANTES de leer las variables.
# Necesario porque el skip de los tests usa os.getenv("TEST_DATABASE_URL"), y
# os.getenv NO lee el .env por sí solo (eso solo lo hace pydantic-settings).
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Secreto JWT de pruebas (no usar en producción).
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-not-for-prod-please-change")
os.environ.setdefault("ENVIRONMENT", "test")

# Si hay una DB de test, forzar que la app la use (precede a .env en pydantic-settings).
_test_db = os.getenv("TEST_DATABASE_URL")
if _test_db:
    os.environ["DATABASE_URL"] = _test_db
else:
    # Placeholder para que settings cargue; los tests de integración se saltan solos.
    os.environ.setdefault(
        "DATABASE_URL", "postgresql+asyncpg://localhost:5432/placeholder"
    )
