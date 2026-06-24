"""Tests unitarios de catálogo: slugify + reglas de producto (sin DB)."""

from __future__ import annotations

from uuid import uuid4

from src.modules.catalogo.application.use_cases import _slugify
from src.modules.catalogo.domain.entities import Producto


def test_slugify_normaliza() -> None:
    assert _slugify("  Crema Facial Suave!! ") == "crema-facial-suave"


def test_slugify_vacio_devuelve_fallback() -> None:
    assert _slugify("   ") == "item"


def test_producto_variable() -> None:
    p = Producto(tenant_id=uuid4(), sku="X", nombre="X", slug="x", tipo="variable")
    assert p.es_variable is True


def test_producto_soft_delete() -> None:
    p = Producto(tenant_id=uuid4(), sku="X", nombre="X", slug="x")
    assert p.activo is True
    p.desactivar()
    assert p.activo is False
