"""Dominio del módulo ecommerce (unit): carrito y cuenta."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from src.modules.ecommerce.domain.entities import (
    Carrito,
    CuentaClienteWeb,
    TokenCuentaWeb,
)

P1, P2 = uuid4(), uuid4()


def _ahora():
    return datetime.now(timezone.utc)


def test_set_item_agrega_y_suma_cantidad():
    c = Carrito(tenant_id=uuid4())
    c.set_item(producto_id=P1, cantidad=2, nombre_snapshot="Crema")
    c.set_item(producto_id=P1, cantidad=3)  # mismo producto → suma
    assert len(c.items) == 1
    assert c.items[0].cantidad == 5
    assert c.items[0].nombre_snapshot == "Crema"  # conserva snapshot


def test_actualizar_cantidad_y_eliminar():
    c = Carrito(tenant_id=uuid4())
    c.set_item(producto_id=P1, cantidad=2)
    c.set_item(producto_id=P2, cantidad=1)
    c.actualizar_cantidad(P1, 10)
    assert c.items[0].cantidad == 10
    c.actualizar_cantidad(P2, 0)  # 0 → elimina
    assert all(i.producto_id != P2 for i in c.items)
    c.eliminar(P1)
    assert c.items == []


def test_fusionar_carritos():
    anonimo = Carrito(tenant_id=uuid4())
    anonimo.set_item(producto_id=P1, cantidad=2)
    anonimo.set_item(producto_id=P2, cantidad=1)
    cuenta = Carrito(tenant_id=uuid4())
    cuenta.set_item(producto_id=P1, cantidad=1)
    cuenta.fusionar(anonimo)
    items = {i.producto_id: i.cantidad for i in cuenta.items}
    assert items[P1] == 3  # 1 + 2
    assert items[P2] == 1


def test_cuenta_es_oauth():
    sin = CuentaClienteWeb(email="a@b.com", password_hash="x")
    con = CuentaClienteWeb(email="c@d.com", proveedor_oauth="google")
    assert sin.es_oauth is False
    assert con.es_oauth is True


def test_token_es_valido():
    t = TokenCuentaWeb(
        cuenta_cliente_id=uuid4(), proposito="verificacion", token_hash="h",
        expira_en=_ahora() + timedelta(hours=1),
    )
    assert t.es_valido(_ahora(), "verificacion") is True
    assert t.es_valido(_ahora(), "reset") is False  # propósito distinto
    t.usado = True
    assert t.es_valido(_ahora(), "verificacion") is False
    expirado = TokenCuentaWeb(
        cuenta_cliente_id=uuid4(), proposito="reset", token_hash="h",
        expira_en=_ahora() - timedelta(minutes=1),
    )
    assert expirado.es_valido(_ahora(), "reset") is False
