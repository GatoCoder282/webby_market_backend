"""Builder Pattern: mensaje de WhatsApp del pedido (capa domain, pura).

Construye el texto del resumen del pedido y la URL wa.me. Sin dependencias de
infraestructura: recibe datos planos (entidad Pedido + items + datos del cliente).
"""

from __future__ import annotations

from urllib.parse import quote

from src.modules.pedidos.domain.entities import Pedido, PedidoItem


class WhatsAppMensajeBuilder:
    def __init__(self) -> None:
        self._tienda: str = "Pedido"
        self._numero_pedido: str = ""
        self._cliente: str = "Cliente"
        self._tipo: str = "Público"
        self._items: list[PedidoItem] = []
        self._subtotal = "0"
        self._descuento = "0"
        self._total = "0"
        self._moneda = "Bs."
        self._notas: str | None = None

    def con_tienda(self, nombre: str) -> "WhatsAppMensajeBuilder":
        self._tienda = nombre
        return self

    def con_cliente(self, nombre: str, tipo: str) -> "WhatsAppMensajeBuilder":
        self._cliente = nombre
        self._tipo = "Profesional" if tipo == "profesional" else "Público"
        return self

    def con_pedido(self, pedido: Pedido) -> "WhatsAppMensajeBuilder":
        self._numero_pedido = pedido.numero_pedido
        self._items = pedido.items
        self._subtotal = f"{pedido.subtotal:.2f}"
        self._descuento = f"{pedido.descuento_total:.2f}"
        self._total = f"{pedido.total:.2f}"
        self._notas = pedido.notas_cliente
        return self

    def construir_texto(self) -> str:
        lineas = [
            f"*{self._tienda} — Nuevo Pedido*",
            f"Pedido: {self._numero_pedido}",
            f"Cliente: {self._cliente}",
            f"Tipo: {self._tipo}",
            "",
            "Productos:",
        ]
        for item in self._items:
            lineas.append(
                f"- {item.nombre_snapshot} x{item.cantidad} — "
                f"{self._moneda} {item.precio_snapshot:.2f}"
            )
        lineas += [
            "",
            f"Subtotal: {self._moneda} {self._subtotal}",
            f"Descuento: {self._moneda} {self._descuento}",
            f"*TOTAL: {self._moneda} {self._total}*",
        ]
        if self._notas:
            lineas += ["", f"Notas: {self._notas}"]
        return "\n".join(lineas)

    def construir_url(self, numero_whatsapp: str) -> str:
        numero = "".join(ch for ch in numero_whatsapp if ch.isdigit())
        return f"https://wa.me/{numero}?text={quote(self.construir_texto())}"
