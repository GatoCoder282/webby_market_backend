"""DTOs del módulo catálogo (capa application)."""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from src.modules.catalogo.domain.entities import (
    Categoria,
    Etiqueta,
    Marca,
    Producto,
    ProductoImagen,
    ProductoVariante,
)


@dataclass(frozen=True)
class CategoriaDTO:
    id: UUID
    nombre: str
    slug: str
    parent_id: UUID | None
    orden: int
    activa: bool

    @classmethod
    def from_entity(cls, c: Categoria) -> "CategoriaDTO":
        return cls(
            id=c.id, nombre=c.nombre, slug=c.slug, parent_id=c.parent_id,
            orden=c.orden, activa=c.activa,
        )


@dataclass(frozen=True)
class MarcaDTO:
    id: UUID
    nombre: str
    slug: str
    activa: bool

    @classmethod
    def from_entity(cls, m: Marca) -> "MarcaDTO":
        return cls(id=m.id, nombre=m.nombre, slug=m.slug, activa=m.activa)


@dataclass(frozen=True)
class EtiquetaDTO:
    id: UUID
    nombre: str
    slug: str

    @classmethod
    def from_entity(cls, e: Etiqueta) -> "EtiquetaDTO":
        return cls(id=e.id, nombre=e.nombre, slug=e.slug)


@dataclass(frozen=True)
class VarianteDTO:
    id: UUID
    sku_variante: str
    atributos: dict
    activa: bool

    @classmethod
    def from_entity(cls, v: ProductoVariante) -> "VarianteDTO":
        return cls(id=v.id, sku_variante=v.sku_variante, atributos=v.atributos, activa=v.activa)


@dataclass(frozen=True)
class ImagenDTO:
    id: UUID
    url: str
    orden: int
    es_principal: bool
    alt_text: str | None

    @classmethod
    def from_entity(cls, i: ProductoImagen) -> "ImagenDTO":
        return cls(id=i.id, url=i.url, orden=i.orden, es_principal=i.es_principal, alt_text=i.alt_text)


@dataclass(frozen=True)
class ProductoDTO:
    id: UUID
    sku: str
    nombre: str
    slug: str
    tipo: str
    activo: bool
    destacado: bool
    categoria_id: UUID | None
    marca_id: UUID | None

    @classmethod
    def from_entity(cls, p: Producto) -> "ProductoDTO":
        return cls(
            id=p.id, sku=p.sku, nombre=p.nombre, slug=p.slug, tipo=p.tipo,
            activo=p.activo, destacado=p.destacado,
            categoria_id=p.categoria_id, marca_id=p.marca_id,
        )


@dataclass(frozen=True)
class ProductoDetalleDTO:
    producto: ProductoDTO
    descripcion: str | None
    descripcion_corta: str | None
    imagenes: list[ImagenDTO] = field(default_factory=list)
    variantes: list[VarianteDTO] = field(default_factory=list)
    etiquetas: list[EtiquetaDTO] = field(default_factory=list)
