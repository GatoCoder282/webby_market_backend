"""Entidades del módulo catálogo (capa domain, pura)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.shared.domain.entity import Entity

TIPOS_PRODUCTO = ("simple", "variable", "servicio")
TIPOS_RELACION = ("combina_con", "similar", "accesorio")


@dataclass(eq=False, kw_only=True)
class Categoria(Entity):
    tenant_id: UUID
    nombre: str
    slug: str
    parent_id: UUID | None = None
    descripcion: str | None = None
    imagen_url: str | None = None
    orden: int = 0
    activa: bool = True


@dataclass(eq=False, kw_only=True)
class Marca(Entity):
    tenant_id: UUID
    nombre: str
    slug: str
    logo_url: str | None = None
    activa: bool = True


@dataclass(eq=False, kw_only=True)
class Etiqueta(Entity):
    tenant_id: UUID
    nombre: str
    slug: str


@dataclass(eq=False, kw_only=True)
class Producto(Entity):
    tenant_id: UUID
    sku: str
    nombre: str
    slug: str
    descripcion: str | None = None
    descripcion_corta: str | None = None
    categoria_id: UUID | None = None
    marca_id: UUID | None = None
    tipo: str = "simple"
    activo: bool = True
    destacado: bool = False
    es_digital: bool = False
    peso: Decimal | None = None
    dimensiones: dict | None = None
    metadatos_seo: dict | None = None
    creado_en: datetime | None = None

    @property
    def es_variable(self) -> bool:
        return self.tipo == "variable"

    def desactivar(self) -> None:
        self.activo = False

    def activar(self) -> None:
        self.activo = True


@dataclass(eq=False, kw_only=True)
class ProductoVariante(Entity):
    tenant_id: UUID
    producto_id: UUID
    sku_variante: str
    atributos: dict = field(default_factory=dict)
    activa: bool = True


@dataclass(eq=False, kw_only=True)
class ProductoImagen(Entity):
    tenant_id: UUID
    producto_id: UUID
    url: str
    orden: int = 0
    es_principal: bool = False
    alt_text: str | None = None


@dataclass(eq=False, kw_only=True)
class ProductoRelacion(Entity):
    tenant_id: UUID
    producto_id: UUID
    producto_relacionado_id: UUID
    tipo: str = "combina_con"
    orden: int = 0
