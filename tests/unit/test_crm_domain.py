"""Tests unitarios del dominio CRM (sin DB)."""

from __future__ import annotations

from uuid import uuid4

from src.modules.crm.domain.entities import Cliente, formatear_codigo_cliente


def test_formatear_codigo_cliente() -> None:
    assert formatear_codigo_cliente(1) == "CLI-00001"
    assert formatear_codigo_cliente(42) == "CLI-00042"
    assert formatear_codigo_cliente(12345) == "CLI-12345"


def test_nombre_completo_persona() -> None:
    c = Cliente(
        tenant_id=uuid4(), codigo_cliente="CLI-00001", nombre="Ana", apellido="Pérez"
    )
    assert c.nombre_completo == "Ana Pérez"


def test_nombre_completo_empresa_usa_razon_social() -> None:
    c = Cliente(
        tenant_id=uuid4(), codigo_cliente="CLI-00002", nombre="contacto",
        tipo="empresa", razon_social="ACME SRL",
    )
    assert c.nombre_completo == "ACME SRL"


def test_es_profesional() -> None:
    c = Cliente(
        tenant_id=uuid4(), codigo_cliente="CLI-00003", nombre="Pro", tipo="profesional"
    )
    assert c.es_profesional is True
