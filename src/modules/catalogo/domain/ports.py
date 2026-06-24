"""Ports del módulo catálogo (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID

from src.modules.catalogo.domain.entities import (
    Categoria,
    Etiqueta,
    Marca,
    Producto,
    ProductoImagen,
    ProductoRelacion,
    ProductoVariante,
)


@dataclass(frozen=True)
class FiltrosProducto:
    categoria_id: UUID | None = None
    etiqueta_slug: str | None = None
    tipo: str | None = None
    destacado: bool | None = None
    solo_activos: bool = False
    busqueda: str | None = None
    limit: int = 50
    offset: int = 0


class CategoriaRepository(ABC):
    @abstractmethod
    async def add(self, categoria: Categoria) -> None: ...
    @abstractmethod
    async def get_by_id(self, categoria_id: UUID) -> Categoria | None: ...
    @abstractmethod
    async def get_by_slug(self, slug: str) -> Categoria | None: ...
    @abstractmethod
    async def update(self, categoria: Categoria) -> None: ...
    @abstractmethod
    async def listar(self) -> list[Categoria]: ...


class MarcaRepository(ABC):
    @abstractmethod
    async def add(self, marca: Marca) -> None: ...
    @abstractmethod
    async def get_by_slug(self, slug: str) -> Marca | None: ...
    @abstractmethod
    async def listar(self) -> list[Marca]: ...


class EtiquetaRepository(ABC):
    @abstractmethod
    async def add(self, etiqueta: Etiqueta) -> None: ...
    @abstractmethod
    async def get_by_slug(self, slug: str) -> Etiqueta | None: ...
    @abstractmethod
    async def listar(self) -> list[Etiqueta]: ...


class ProductoRepository(ABC):
    # Producto (raíz del agregado)
    @abstractmethod
    async def add(self, producto: Producto) -> None: ...
    @abstractmethod
    async def get_by_id(self, producto_id: UUID) -> Producto | None: ...
    @abstractmethod
    async def get_by_slug(self, slug: str) -> Producto | None: ...
    @abstractmethod
    async def get_by_sku(self, sku: str) -> Producto | None: ...
    @abstractmethod
    async def update(self, producto: Producto) -> None: ...
    @abstractmethod
    async def listar(self, filtros: FiltrosProducto) -> list[Producto]: ...

    # Imágenes
    @abstractmethod
    async def add_imagen(self, imagen: ProductoImagen) -> None: ...
    @abstractmethod
    async def list_imagenes(self, producto_id: UUID) -> list[ProductoImagen]: ...
    @abstractmethod
    async def get_imagen(self, imagen_id: UUID) -> ProductoImagen | None: ...
    @abstractmethod
    async def delete_imagen(self, imagen_id: UUID) -> None: ...
    @abstractmethod
    async def set_orden_imagen(self, imagen_id: UUID, orden: int) -> None: ...
    @abstractmethod
    async def clear_imagen_principal(self, producto_id: UUID) -> None: ...

    # Variantes
    @abstractmethod
    async def add_variante(self, variante: ProductoVariante) -> None: ...
    @abstractmethod
    async def get_variante(self, variante_id: UUID) -> ProductoVariante | None: ...
    @abstractmethod
    async def update_variante(self, variante: ProductoVariante) -> None: ...
    @abstractmethod
    async def list_variantes(self, producto_id: UUID) -> list[ProductoVariante]: ...

    # Relaciones
    @abstractmethod
    async def add_relacion(self, relacion: ProductoRelacion) -> None: ...
    @abstractmethod
    async def get_relacion(self, relacion_id: UUID) -> ProductoRelacion | None: ...
    @abstractmethod
    async def delete_relacion(self, relacion_id: UUID) -> None: ...
    @abstractmethod
    async def list_relacionados(
        self, producto_id: UUID, tipo: str | None = None
    ) -> list[Producto]: ...

    # Etiquetas del producto (asociación N:M)
    @abstractmethod
    async def set_etiquetas(self, producto_id: UUID, etiqueta_ids: list[UUID]) -> None: ...
    @abstractmethod
    async def list_etiquetas(self, producto_id: UUID) -> list[Etiqueta]: ...
