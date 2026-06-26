"""Use cases del módulo catálogo (capa application).

Por volumen, se agrupan en servicios de aplicación por agregado (cada método es un
caso de uso). Todos dependen solo del Protocol CatalogoUnitOfWork (ports).
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable, Sequence
from uuid import UUID

from src.modules.catalogo.application.dtos import (
    CategoriaDTO,
    EtiquetaDTO,
    ImagenDTO,
    MarcaDTO,
    ProductoDetalleDTO,
    ProductoDTO,
    VarianteDTO,
)
from src.modules.catalogo.application.unit_of_work import CatalogoUnitOfWork
from src.modules.catalogo.domain.entities import (
    Categoria,
    Etiqueta,
    Marca,
    Producto,
    ProductoImagen,
    ProductoRelacion,
    ProductoVariante,
    TIPOS_PRODUCTO,
)
from src.modules.catalogo.domain.ports import FiltrosProducto
from src.shared.application.ports.storage_service import StorageService
from src.shared.domain.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower())
    return slug.strip("-") or "item"


async def _slug_unico(
    get_by_slug: Callable[[str], Awaitable[object | None]], base: str
) -> str:
    candidato, i = base, 2
    while await get_by_slug(candidato) is not None:
        candidato = f"{base}-{i}"
        i += 1
        if i > 100:
            raise ConflictError("No se pudo generar un slug único.")
    return candidato


class ProductoUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self,
        *,
        tenant_id: UUID,
        sku: str,
        nombre: str,
        slug: str | None = None,
        descripcion: str | None = None,
        descripcion_corta: str | None = None,
        categoria_id: UUID | None = None,
        marca_id: UUID | None = None,
        tipo: str = "simple",
        destacado: bool = False,
        es_digital: bool = False,
        etiqueta_ids: Sequence[UUID] = (),
    ) -> ProductoDTO:
        sku, nombre = sku.strip(), nombre.strip()
        if not sku or not nombre:
            raise ValidationError("SKU y nombre son obligatorios.")
        if tipo not in TIPOS_PRODUCTO:
            raise ValidationError(f"Tipo inválido: {tipo}")

        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.productos.get_by_sku(sku) is not None:
                raise ConflictError(f"Ya existe un producto con SKU '{sku}'.")
            if slug:
                if await uow.productos.get_by_slug(slug.strip()) is not None:
                    raise ConflictError(f"El slug '{slug}' ya está en uso.")
                slug_final = slug.strip()
            else:
                slug_final = await _slug_unico(uow.productos.get_by_slug, _slugify(nombre))

            producto = Producto(
                tenant_id=tenant_id, sku=sku, nombre=nombre, slug=slug_final,
                descripcion=descripcion, descripcion_corta=descripcion_corta,
                categoria_id=categoria_id, marca_id=marca_id, tipo=tipo,
                destacado=destacado, es_digital=es_digital,
            )
            await uow.productos.add(producto)
            if etiqueta_ids:
                await uow.productos.set_etiquetas(producto.id, list(etiqueta_ids))
            await uow.commit()
            return ProductoDTO.from_entity(producto)

    async def editar(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        nombre: str | None = None,
        descripcion: str | None = None,
        descripcion_corta: str | None = None,
        categoria_id: UUID | None = None,
        marca_id: UUID | None = None,
        destacado: bool | None = None,
        etiqueta_ids: Sequence[UUID] | None = None,
    ) -> ProductoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            producto = await uow.productos.get_by_id(producto_id)
            if producto is None:
                raise NotFoundError("Producto no encontrado.")
            if nombre is not None:
                producto.nombre = nombre.strip()
            if descripcion is not None:
                producto.descripcion = descripcion
            if descripcion_corta is not None:
                producto.descripcion_corta = descripcion_corta
            if categoria_id is not None:
                producto.categoria_id = categoria_id
            if marca_id is not None:
                producto.marca_id = marca_id
            if destacado is not None:
                producto.destacado = destacado
            await uow.productos.update(producto)
            if etiqueta_ids is not None:
                await uow.productos.set_etiquetas(producto.id, list(etiqueta_ids))
            await uow.commit()
            return ProductoDTO.from_entity(producto)

    async def toggle_activo(self, *, tenant_id: UUID, producto_id: UUID) -> ProductoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            producto = await uow.productos.get_by_id(producto_id)
            if producto is None:
                raise NotFoundError("Producto no encontrado.")
            producto.activo = not producto.activo
            await uow.productos.update(producto)
            await uow.commit()
            return ProductoDTO.from_entity(producto)

    async def obtener(
        self, *, tenant_id: UUID, slug: str | None = None, producto_id: UUID | None = None
    ) -> ProductoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if slug is not None:
                producto = await uow.productos.get_by_slug(slug)
            elif producto_id is not None:
                producto = await uow.productos.get_by_id(producto_id)
            else:
                raise ValidationError("Se requiere slug o id.")
            if producto is None:
                raise NotFoundError("Producto no encontrado.")
            imagenes = await uow.productos.list_imagenes(producto.id)
            variantes = await uow.productos.list_variantes(producto.id)
            etiquetas = await uow.productos.list_etiquetas(producto.id)
            return ProductoDetalleDTO(
                producto=ProductoDTO.from_entity(producto),
                descripcion=producto.descripcion,
                descripcion_corta=producto.descripcion_corta,
                imagenes=[ImagenDTO.from_entity(i) for i in imagenes],
                variantes=[VarianteDTO.from_entity(v) for v in variantes],
                etiquetas=[EtiquetaDTO.from_entity(e) for e in etiquetas],
            )

    async def listar(
        self, *, tenant_id: UUID, filtros: FiltrosProducto
    ) -> list[ProductoDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            productos = await uow.productos.listar(filtros)
            return [ProductoDTO.from_entity(p) for p in productos]


class ProductoImagenUseCases:
    def __init__(
        self, uow: CatalogoUnitOfWork, storage: StorageService | None = None
    ) -> None:
        self._uow = uow
        self._storage = storage

    async def agregar_archivo(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        content: bytes,
        filename: str,
        alt_text: str | None = None,
        es_principal: bool = False,
    ) -> ImagenDTO:
        """Sube el archivo al storage (Cloudinary) y persiste la URL pública."""
        if self._storage is None:
            raise ValidationError("Storage no configurado para subir imágenes.")
        if not content:
            raise ValidationError("El archivo de imagen está vacío.")
        stored = await self._storage.upload(
            content=content, filename=filename,
            folder=f"webby/{tenant_id}/productos",
        )
        return await self.agregar(
            tenant_id=tenant_id, producto_id=producto_id, url=stored.url,
            alt_text=alt_text, es_principal=es_principal,
        )

    async def agregar(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        url: str,
        alt_text: str | None = None,
        es_principal: bool = False,
    ) -> ImagenDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.productos.get_by_id(producto_id) is None:
                raise NotFoundError("Producto no encontrado.")
            existentes = await uow.productos.list_imagenes(producto_id)
            principal = es_principal or len(existentes) == 0
            if principal:
                await uow.productos.clear_imagen_principal(producto_id)
            imagen = ProductoImagen(
                tenant_id=tenant_id, producto_id=producto_id, url=url,
                orden=len(existentes), es_principal=principal, alt_text=alt_text,
            )
            await uow.productos.add_imagen(imagen)
            await uow.commit()
            return ImagenDTO.from_entity(imagen)

    async def reordenar(
        self, *, tenant_id: UUID, producto_id: UUID, orden: list[tuple[UUID, int]]
    ) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            for imagen_id, pos in orden:
                await uow.productos.set_orden_imagen(imagen_id, pos)
            await uow.commit()

    async def eliminar(self, *, tenant_id: UUID, imagen_id: UUID) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.productos.get_imagen(imagen_id) is None:
                raise NotFoundError("Imagen no encontrada.")
            await uow.productos.delete_imagen(imagen_id)
            await uow.commit()


class ProductoVarianteUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def agregar(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        sku_variante: str,
        atributos: dict,
    ) -> VarianteDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            producto = await uow.productos.get_by_id(producto_id)
            if producto is None:
                raise NotFoundError("Producto no encontrado.")
            if not producto.es_variable:
                raise ValidationError(
                    "Solo los productos de tipo 'variable' pueden tener variantes."
                )
            variante = ProductoVariante(
                tenant_id=tenant_id, producto_id=producto_id,
                sku_variante=sku_variante.strip(), atributos=atributos,
            )
            await uow.productos.add_variante(variante)
            await uow.commit()
            return VarianteDTO.from_entity(variante)

    async def editar(
        self,
        *,
        tenant_id: UUID,
        variante_id: UUID,
        atributos: dict | None = None,
        activa: bool | None = None,
    ) -> VarianteDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            variante = await uow.productos.get_variante(variante_id)
            if variante is None:
                raise NotFoundError("Variante no encontrada.")
            if atributos is not None:
                variante.atributos = atributos
            if activa is not None:
                variante.activa = activa
            await uow.productos.update_variante(variante)
            await uow.commit()
            return VarianteDTO.from_entity(variante)


class ProductoRelacionUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def agregar(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        producto_relacionado_id: UUID,
        tipo: str = "combina_con",
        orden: int = 0,
    ) -> UUID:
        if producto_id == producto_relacionado_id:
            raise ValidationError("Un producto no puede relacionarse consigo mismo.")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.productos.get_by_id(producto_id) is None:
                raise NotFoundError("Producto no encontrado.")
            if await uow.productos.get_by_id(producto_relacionado_id) is None:
                raise NotFoundError("Producto relacionado no encontrado.")
            relacion = ProductoRelacion(
                tenant_id=tenant_id, producto_id=producto_id,
                producto_relacionado_id=producto_relacionado_id, tipo=tipo, orden=orden,
            )
            await uow.productos.add_relacion(relacion)
            await uow.commit()
            return relacion.id

    async def eliminar(self, *, tenant_id: UUID, relacion_id: UUID) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.productos.get_relacion(relacion_id) is None:
                raise NotFoundError("Relación no encontrada.")
            await uow.productos.delete_relacion(relacion_id)
            await uow.commit()

    async def recomendaciones(
        self, *, tenant_id: UUID, producto_id: UUID
    ) -> list[ProductoDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            productos = await uow.productos.list_relacionados(producto_id, tipo="combina_con")
            return [ProductoDTO.from_entity(p) for p in productos]


class CategoriaUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self,
        *,
        tenant_id: UUID,
        nombre: str,
        slug: str | None = None,
        parent_id: UUID | None = None,
        descripcion: str | None = None,
        orden: int = 0,
    ) -> CategoriaDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if parent_id is not None and await uow.categorias.get_by_id(parent_id) is None:
                raise NotFoundError("La categoría madre (parent_id) no existe.")
            slug_final = (
                slug.strip() if slug
                else await _slug_unico(uow.categorias.get_by_slug, _slugify(nombre))
            )
            if slug and await uow.categorias.get_by_slug(slug_final) is not None:
                raise ConflictError(f"El slug '{slug_final}' ya está en uso.")
            categoria = Categoria(
                tenant_id=tenant_id, nombre=nombre.strip(), slug=slug_final,
                parent_id=parent_id, descripcion=descripcion, orden=orden,
            )
            await uow.categorias.add(categoria)
            await uow.commit()
            return CategoriaDTO.from_entity(categoria)

    async def editar(
        self,
        *,
        tenant_id: UUID,
        categoria_id: UUID,
        nombre: str | None = None,
        orden: int | None = None,
        activa: bool | None = None,
    ) -> CategoriaDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            categoria = await uow.categorias.get_by_id(categoria_id)
            if categoria is None:
                raise NotFoundError("Categoría no encontrada.")
            if nombre is not None:
                categoria.nombre = nombre.strip()
            if orden is not None:
                categoria.orden = orden
            if activa is not None:
                categoria.activa = activa
            await uow.categorias.update(categoria)
            await uow.commit()
            return CategoriaDTO.from_entity(categoria)

    async def listar(self, *, tenant_id: UUID) -> list[CategoriaDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [CategoriaDTO.from_entity(c) for c in await uow.categorias.listar()]


class MarcaUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self, *, tenant_id: UUID, nombre: str, slug: str | None = None
    ) -> MarcaDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            slug_final = (
                slug.strip() if slug
                else await _slug_unico(uow.marcas.get_by_slug, _slugify(nombre))
            )
            if slug and await uow.marcas.get_by_slug(slug_final) is not None:
                raise ConflictError(f"El slug '{slug_final}' ya está en uso.")
            marca = Marca(tenant_id=tenant_id, nombre=nombre.strip(), slug=slug_final)
            await uow.marcas.add(marca)
            await uow.commit()
            return MarcaDTO.from_entity(marca)

    async def listar(self, *, tenant_id: UUID) -> list[MarcaDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [MarcaDTO.from_entity(m) for m in await uow.marcas.listar()]


class EtiquetaUseCases:
    def __init__(self, uow: CatalogoUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self, *, tenant_id: UUID, nombre: str, slug: str | None = None
    ) -> EtiquetaDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            slug_final = (
                slug.strip() if slug
                else await _slug_unico(uow.etiquetas.get_by_slug, _slugify(nombre))
            )
            if slug and await uow.etiquetas.get_by_slug(slug_final) is not None:
                raise ConflictError(f"El slug '{slug_final}' ya está en uso.")
            etiqueta = Etiqueta(tenant_id=tenant_id, nombre=nombre.strip(), slug=slug_final)
            await uow.etiquetas.add(etiqueta)
            await uow.commit()
            return EtiquetaDTO.from_entity(etiqueta)

    async def listar(self, *, tenant_id: UUID) -> list[EtiquetaDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [EtiquetaDTO.from_entity(e) for e in await uow.etiquetas.listar()]
