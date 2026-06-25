"""Schemas Pydantic del módulo catálogo (capa infrastructure)."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# ─── Producto ───
class CrearProductoRequest(BaseModel):
    # El slug NO se pide: se genera automáticamente desde el nombre (único por tenant).
    sku: NonEmptyStr
    nombre: NonEmptyStr
    descripcion: str | None = None
    descripcion_corta: str | None = None
    categoria_id: UUID | None = None
    marca_id: UUID | None = None
    tipo: str = "simple"
    destacado: bool = False
    es_digital: bool = False
    etiqueta_ids: list[UUID] = []


class EditarProductoRequest(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    descripcion_corta: str | None = None
    categoria_id: UUID | None = None
    marca_id: UUID | None = None
    destacado: bool | None = None
    etiqueta_ids: list[UUID] | None = None


class ProductoResponse(BaseModel):
    id: UUID
    sku: str
    nombre: str
    slug: str
    tipo: str
    activo: bool
    destacado: bool
    categoria_id: UUID | None
    marca_id: UUID | None


class ImagenResponse(BaseModel):
    id: UUID
    url: str
    orden: int
    es_principal: bool
    alt_text: str | None


class VarianteResponse(BaseModel):
    id: UUID
    sku_variante: str
    atributos: dict
    activa: bool


class EtiquetaResponse(BaseModel):
    id: UUID
    nombre: str
    slug: str


class ProductoDetalleResponse(ProductoResponse):
    descripcion: str | None
    descripcion_corta: str | None
    imagenes: list[ImagenResponse]
    variantes: list[VarianteResponse]
    etiquetas: list[EtiquetaResponse]


# ─── Imágenes / variantes / relaciones ───
class AgregarImagenRequest(BaseModel):
    url: NonEmptyStr
    alt_text: str | None = None
    es_principal: bool = False


class ItemOrden(BaseModel):
    imagen_id: UUID
    orden: int


class ReordenarImagenesRequest(BaseModel):
    items: list[ItemOrden]


class AgregarVarianteRequest(BaseModel):
    sku_variante: NonEmptyStr
    atributos: dict = {}


class EditarVarianteRequest(BaseModel):
    atributos: dict | None = None
    activa: bool | None = None


class AgregarRelacionRequest(BaseModel):
    producto_relacionado_id: UUID
    tipo: str = "combina_con"
    orden: int = 0


# ─── Categoría / marca / etiqueta ───
class CrearCategoriaRequest(BaseModel):
    # parent_id: categoría madre (para subcategorías). Dejar null si es raíz.
    nombre: NonEmptyStr
    parent_id: UUID | None = None
    descripcion: str | None = None
    orden: int = 0


class CategoriaResponse(BaseModel):
    id: UUID
    nombre: str
    slug: str
    parent_id: UUID | None
    orden: int
    activa: bool


class CrearMarcaRequest(BaseModel):
    nombre: NonEmptyStr


class MarcaResponse(BaseModel):
    id: UUID
    nombre: str
    slug: str
    activa: bool


class CrearEtiquetaRequest(BaseModel):
    nombre: NonEmptyStr
