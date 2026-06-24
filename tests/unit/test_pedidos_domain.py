"""Tests unitarios de pedidos: máquina de estados + Builder de WhatsApp (sin DB)."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from src.modules.pedidos.domain.entities import (
    Pedido,
    PedidoItem,
    TransicionInvalidaError,
)
from src.modules.pedidos.domain.whatsapp_builder import WhatsAppMensajeBuilder


def _pedido(estado: str = "nuevo") -> Pedido:
    return Pedido(
        tenant_id=uuid4(), numero_pedido="PED-2026-00001", canal="ecommerce",
        estado=estado,
    )


def test_transicion_valida() -> None:
    pedido = _pedido("nuevo")
    anterior = pedido.cambiar_estado("en_coordinacion")
    assert anterior == "nuevo"
    assert pedido.estado == "en_coordinacion"


def test_transicion_invalida_lanza_error() -> None:
    pedido = _pedido("entregado")
    with pytest.raises(TransicionInvalidaError):
        pedido.cambiar_estado("nuevo")


def test_no_se_puede_cancelar_un_confirmado_via_maquina() -> None:
    pedido = _pedido("confirmado")
    assert pedido.puede_transicionar_a("cancelado") is False
    assert pedido.puede_transicionar_a("en_preparacion") is True


def test_recalcular_totales() -> None:
    pedido = _pedido("nuevo")
    pedido.descuento_total = Decimal("5")
    pedido.items = [
        PedidoItem(
            tenant_id=pedido.tenant_id, pedido_id=pedido.id, producto_id=uuid4(),
            nombre_snapshot="A", precio_snapshot=Decimal("100"), cantidad=2,
        ),
        PedidoItem(
            tenant_id=pedido.tenant_id, pedido_id=pedido.id, producto_id=uuid4(),
            nombre_snapshot="B", precio_snapshot=Decimal("50"), cantidad=1,
        ),
    ]
    pedido.recalcular_totales()
    assert pedido.subtotal == Decimal("250")
    assert pedido.total == Decimal("245")


def test_whatsapp_builder_formato_y_url() -> None:
    pedido = _pedido("nuevo")
    pedido.items = [
        PedidoItem(
            tenant_id=pedido.tenant_id, pedido_id=pedido.id, producto_id=uuid4(),
            nombre_snapshot="Crema Facial", precio_snapshot=Decimal("120"), cantidad=2,
        )
    ]
    pedido.recalcular_totales()
    builder = (
        WhatsAppMensajeBuilder()
        .con_tienda("PIEL RADIANTE BO")
        .con_cliente("Ana Pérez", "profesional")
        .con_pedido(pedido)
    )
    texto = builder.construir_texto()
    assert "PED-2026-00001" in texto
    assert "Crema Facial x2" in texto
    assert "Profesional" in texto
    assert "*TOTAL: Bs. 240.00*" in texto

    url = builder.construir_url("+591 70000000")
    assert url.startswith("https://wa.me/59170000000?text=")
