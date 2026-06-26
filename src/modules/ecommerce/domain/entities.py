"""Entidades del módulo ecommerce (capa domain, pura).

- `CuentaClienteWeb`: identidad GLOBAL del cliente final (sin tenant_id). Se registra
  una sola vez en Webby y puede comprar en cualquier tienda. El `Cliente` (con
  tenant_id, en el módulo crm) se crea en la primera compra/login en ese tenant.
- `Carrito` + `CarritoItem`: el carrito vive por tienda (tenant_id); los ítems son
  value objects que se serializan a JSONB.
- `TokenCuentaWeb`: token de verificación de email o reset de contraseña de la cuenta web.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.shared.domain.entity import Entity

PROVEEDORES_OAUTH = ("google",)
TIPOS_DECLARADOS = ("publico", "profesional")


@dataclass(eq=False, kw_only=True)
class CuentaClienteWeb(Entity):
    """Cuenta global (sin tenant_id). password_hash es None si entró por OAuth."""

    email: str  # normalizado (lowercase), único global
    password_hash: str | None = None
    verificado: bool = False
    activo: bool = True
    nombre: str | None = None
    telefono: str | None = None
    ultimo_login: datetime | None = None
    proveedor_oauth: str | None = None
    oauth_id: str | None = None
    tipo_declarado: str | None = None  # publico | profesional (declaración del cliente)
    datos_profesionales: dict | None = None  # titulo, ci, profesion (revisa el admin)
    creado_en: datetime | None = None

    @property
    def es_oauth(self) -> bool:
        return self.proveedor_oauth is not None


@dataclass(frozen=True)
class CarritoItem:
    """Value object dentro del JSONB del carrito. El precio se recalcula en checkout."""

    producto_id: UUID
    cantidad: int
    variante_id: UUID | None = None
    nombre_snapshot: str | None = None
    precio_snapshot: Decimal | None = None


@dataclass(eq=False, kw_only=True)
class Carrito(Entity):
    tenant_id: UUID
    cuenta_cliente_id: UUID | None = None
    session_id: str | None = None
    items: list[CarritoItem] = field(default_factory=list)
    creado_en: datetime | None = None

    def _idx(self, producto_id: UUID, variante_id: UUID | None) -> int | None:
        for i, it in enumerate(self.items):
            if it.producto_id == producto_id and it.variante_id == variante_id:
                return i
        return None

    def set_item(
        self,
        *,
        producto_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        nombre_snapshot: str | None = None,
        precio_snapshot: Decimal | None = None,
    ) -> None:
        """Agrega o reemplaza la cantidad de un ítem (suma si ya existe)."""
        idx = self._idx(producto_id, variante_id)
        if idx is not None:
            previo = self.items[idx]
            cantidad = previo.cantidad + cantidad
            self.items[idx] = CarritoItem(
                producto_id=producto_id, cantidad=cantidad, variante_id=variante_id,
                nombre_snapshot=nombre_snapshot or previo.nombre_snapshot,
                precio_snapshot=precio_snapshot or previo.precio_snapshot,
            )
        else:
            self.items.append(CarritoItem(
                producto_id=producto_id, cantidad=cantidad, variante_id=variante_id,
                nombre_snapshot=nombre_snapshot, precio_snapshot=precio_snapshot,
            ))

    def actualizar_cantidad(
        self, producto_id: UUID, cantidad: int, variante_id: UUID | None = None
    ) -> None:
        idx = self._idx(producto_id, variante_id)
        if idx is None:
            return
        if cantidad <= 0:
            self.items.pop(idx)
        else:
            previo = self.items[idx]
            self.items[idx] = CarritoItem(
                producto_id=previo.producto_id, cantidad=cantidad,
                variante_id=previo.variante_id, nombre_snapshot=previo.nombre_snapshot,
                precio_snapshot=previo.precio_snapshot,
            )

    def eliminar(self, producto_id: UUID, variante_id: UUID | None = None) -> None:
        idx = self._idx(producto_id, variante_id)
        if idx is not None:
            self.items.pop(idx)

    def vaciar(self) -> None:
        self.items = []

    def fusionar(self, otro: "Carrito") -> None:
        """Fusiona los ítems de otro carrito (p.ej. el anónimo al hacer login)."""
        for it in otro.items:
            self.set_item(
                producto_id=it.producto_id, cantidad=it.cantidad,
                variante_id=it.variante_id, nombre_snapshot=it.nombre_snapshot,
                precio_snapshot=it.precio_snapshot,
            )


@dataclass(eq=False, kw_only=True)
class TokenCuentaWeb(Entity):
    """Token de la cuenta web (se guarda hasheado). proposito: verificacion | reset."""

    cuenta_cliente_id: UUID
    proposito: str
    token_hash: str
    expira_en: datetime
    usado: bool = False

    def es_valido(self, ahora: datetime, proposito: str) -> bool:
        return (
            not self.usado
            and self.proposito == proposito
            and self.expira_en > ahora
        )
