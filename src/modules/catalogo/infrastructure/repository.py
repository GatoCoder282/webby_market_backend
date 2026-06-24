"""Repositorios SQLAlchemy del módulo catálogo (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, func, select, update

from src.modules.catalogo.domain.entities import (
    Categoria,
    Etiqueta,
    Marca,
    Producto,
    ProductoImagen,
    ProductoRelacion,
    ProductoVariante,
)
from src.modules.catalogo.domain.ports import (
    CategoriaRepository,
    EtiquetaRepository,
    FiltrosProducto,
    MarcaRepository,
    ProductoRepository,
)
from src.modules.catalogo.infrastructure.models import (
    CategoriaModel,
    EtiquetaModel,
    MarcaModel,
    ProductoEtiquetaModel,
    ProductoImagenModel,
    ProductoModel,
    ProductoRelacionModel,
    ProductoVarianteModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


# ─── mappers ───
def _categoria(m: CategoriaModel) -> Categoria:
    return Categoria(
        id=m.id, tenant_id=m.tenant_id, nombre=m.nombre, slug=m.slug,
        parent_id=m.parent_id, descripcion=m.descripcion, imagen_url=m.imagen_url,
        orden=m.orden, activa=m.activa,
    )


def _marca(m: MarcaModel) -> Marca:
    return Marca(id=m.id, tenant_id=m.tenant_id, nombre=m.nombre, slug=m.slug,
                 logo_url=m.logo_url, activa=m.activa)


def _etiqueta(m: EtiquetaModel) -> Etiqueta:
    return Etiqueta(id=m.id, tenant_id=m.tenant_id, nombre=m.nombre, slug=m.slug)


def _producto(m: ProductoModel) -> Producto:
    return Producto(
        id=m.id, tenant_id=m.tenant_id, sku=m.sku, nombre=m.nombre, slug=m.slug,
        descripcion=m.descripcion, descripcion_corta=m.descripcion_corta,
        categoria_id=m.categoria_id, marca_id=m.marca_id, tipo=m.tipo,
        activo=m.activo, destacado=m.destacado, es_digital=m.es_digital,
        peso=m.peso, dimensiones=m.dimensiones, metadatos_seo=m.metadatos_seo,
        creado_en=m.creado_en,
    )


def _variante(m: ProductoVarianteModel) -> ProductoVariante:
    return ProductoVariante(
        id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id,
        sku_variante=m.sku_variante, atributos=m.atributos, activa=m.activa,
    )


def _imagen(m: ProductoImagenModel) -> ProductoImagen:
    return ProductoImagen(
        id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id, url=m.url,
        orden=m.orden, es_principal=m.es_principal, alt_text=m.alt_text,
    )


class CategoriaRepositorySQLAlchemy(SQLAlchemyRepository, CategoriaRepository):
    async def add(self, categoria: Categoria) -> None:
        self._session.add(CategoriaModel(
            id=categoria.id, tenant_id=categoria.tenant_id, nombre=categoria.nombre,
            slug=categoria.slug, parent_id=categoria.parent_id,
            descripcion=categoria.descripcion, imagen_url=categoria.imagen_url,
            orden=categoria.orden, activa=categoria.activa,
        ))
        await self._session.flush()

    async def get_by_id(self, categoria_id: UUID) -> Categoria | None:
        m = await self._session.get(CategoriaModel, categoria_id)
        return _categoria(m) if m is not None else None

    async def get_by_slug(self, slug: str) -> Categoria | None:
        stmt = select(CategoriaModel).where(CategoriaModel.slug == slug)
        if self._tenant_id is not None:
            stmt = stmt.where(CategoriaModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _categoria(m) if m is not None else None

    async def update(self, categoria: Categoria) -> None:
        await self._session.merge(CategoriaModel(
            id=categoria.id, tenant_id=categoria.tenant_id, nombre=categoria.nombre,
            slug=categoria.slug, parent_id=categoria.parent_id,
            descripcion=categoria.descripcion, imagen_url=categoria.imagen_url,
            orden=categoria.orden, activa=categoria.activa,
        ))
        await self._session.flush()

    async def listar(self) -> list[Categoria]:
        stmt = select(CategoriaModel)
        if self._tenant_id is not None:
            stmt = stmt.where(CategoriaModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(CategoriaModel.orden.asc(), CategoriaModel.nombre.asc())
        return [_categoria(m) for m in (await self._session.execute(stmt)).scalars()]


class MarcaRepositorySQLAlchemy(SQLAlchemyRepository, MarcaRepository):
    async def add(self, marca: Marca) -> None:
        self._session.add(MarcaModel(
            id=marca.id, tenant_id=marca.tenant_id, nombre=marca.nombre,
            slug=marca.slug, logo_url=marca.logo_url, activa=marca.activa,
        ))
        await self._session.flush()

    async def get_by_slug(self, slug: str) -> Marca | None:
        stmt = select(MarcaModel).where(MarcaModel.slug == slug)
        if self._tenant_id is not None:
            stmt = stmt.where(MarcaModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _marca(m) if m is not None else None

    async def listar(self) -> list[Marca]:
        stmt = select(MarcaModel)
        if self._tenant_id is not None:
            stmt = stmt.where(MarcaModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(MarcaModel.nombre.asc())
        return [_marca(m) for m in (await self._session.execute(stmt)).scalars()]


class EtiquetaRepositorySQLAlchemy(SQLAlchemyRepository, EtiquetaRepository):
    async def add(self, etiqueta: Etiqueta) -> None:
        self._session.add(EtiquetaModel(
            id=etiqueta.id, tenant_id=etiqueta.tenant_id,
            nombre=etiqueta.nombre, slug=etiqueta.slug,
        ))
        await self._session.flush()

    async def get_by_slug(self, slug: str) -> Etiqueta | None:
        stmt = select(EtiquetaModel).where(EtiquetaModel.slug == slug)
        if self._tenant_id is not None:
            stmt = stmt.where(EtiquetaModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _etiqueta(m) if m is not None else None

    async def listar(self) -> list[Etiqueta]:
        stmt = select(EtiquetaModel)
        if self._tenant_id is not None:
            stmt = stmt.where(EtiquetaModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(EtiquetaModel.nombre.asc())
        return [_etiqueta(m) for m in (await self._session.execute(stmt)).scalars()]


class ProductoRepositorySQLAlchemy(SQLAlchemyRepository, ProductoRepository):
    def _scope(self, stmt, model=ProductoModel):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(model.tenant_id == self._tenant_id)
        return stmt

    async def add(self, producto: Producto) -> None:
        self._session.add(ProductoModel(
            id=producto.id, tenant_id=producto.tenant_id, sku=producto.sku,
            nombre=producto.nombre, slug=producto.slug, descripcion=producto.descripcion,
            descripcion_corta=producto.descripcion_corta, categoria_id=producto.categoria_id,
            marca_id=producto.marca_id, tipo=producto.tipo, activo=producto.activo,
            destacado=producto.destacado, es_digital=producto.es_digital,
            peso=producto.peso, dimensiones=producto.dimensiones,
            metadatos_seo=producto.metadatos_seo,
        ))
        await self._session.flush()

    async def get_by_id(self, producto_id: UUID) -> Producto | None:
        stmt = self._scope(select(ProductoModel).where(ProductoModel.id == producto_id))
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _producto(m) if m is not None else None

    async def get_by_slug(self, slug: str) -> Producto | None:
        stmt = self._scope(select(ProductoModel).where(ProductoModel.slug == slug))
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _producto(m) if m is not None else None

    async def get_by_sku(self, sku: str) -> Producto | None:
        stmt = self._scope(select(ProductoModel).where(ProductoModel.sku == sku))
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _producto(m) if m is not None else None

    async def update(self, producto: Producto) -> None:
        await self._session.merge(ProductoModel(
            id=producto.id, tenant_id=producto.tenant_id, sku=producto.sku,
            nombre=producto.nombre, slug=producto.slug, descripcion=producto.descripcion,
            descripcion_corta=producto.descripcion_corta, categoria_id=producto.categoria_id,
            marca_id=producto.marca_id, tipo=producto.tipo, activo=producto.activo,
            destacado=producto.destacado, es_digital=producto.es_digital,
            peso=producto.peso, dimensiones=producto.dimensiones,
            metadatos_seo=producto.metadatos_seo, creado_en=producto.creado_en,
        ))
        await self._session.flush()

    async def listar(self, filtros: FiltrosProducto) -> list[Producto]:
        stmt = self._scope(select(ProductoModel))
        if filtros.categoria_id is not None:
            stmt = stmt.where(ProductoModel.categoria_id == filtros.categoria_id)
        if filtros.tipo is not None:
            stmt = stmt.where(ProductoModel.tipo == filtros.tipo)
        if filtros.destacado is not None:
            stmt = stmt.where(ProductoModel.destacado.is_(filtros.destacado))
        if filtros.solo_activos:
            stmt = stmt.where(ProductoModel.activo.is_(True))
        if filtros.etiqueta_slug:
            stmt = (
                stmt.join(
                    ProductoEtiquetaModel,
                    ProductoEtiquetaModel.producto_id == ProductoModel.id,
                )
                .join(EtiquetaModel, EtiquetaModel.id == ProductoEtiquetaModel.etiqueta_id)
                .where(EtiquetaModel.slug == filtros.etiqueta_slug)
            )
        if filtros.busqueda:
            stmt = stmt.where(
                ProductoModel.search_vector.op("@@")(
                    func.plainto_tsquery("spanish", filtros.busqueda)
                )
            )
        stmt = (
            stmt.order_by(ProductoModel.creado_en.desc())
            .limit(filtros.limit)
            .offset(filtros.offset)
        )
        return [_producto(m) for m in (await self._session.execute(stmt)).scalars()]

    # ── imágenes ──
    async def add_imagen(self, imagen: ProductoImagen) -> None:
        self._session.add(ProductoImagenModel(
            id=imagen.id, tenant_id=imagen.tenant_id, producto_id=imagen.producto_id,
            url=imagen.url, orden=imagen.orden, es_principal=imagen.es_principal,
            alt_text=imagen.alt_text,
        ))
        await self._session.flush()

    async def list_imagenes(self, producto_id: UUID) -> list[ProductoImagen]:
        stmt = self._scope(
            select(ProductoImagenModel).where(
                ProductoImagenModel.producto_id == producto_id
            ),
            ProductoImagenModel,
        ).order_by(ProductoImagenModel.orden.asc())
        return [_imagen(m) for m in (await self._session.execute(stmt)).scalars()]

    async def get_imagen(self, imagen_id: UUID) -> ProductoImagen | None:
        m = await self._session.get(ProductoImagenModel, imagen_id)
        return _imagen(m) if m is not None else None

    async def delete_imagen(self, imagen_id: UUID) -> None:
        await self._session.execute(
            self._scope(
                delete(ProductoImagenModel).where(ProductoImagenModel.id == imagen_id),
                ProductoImagenModel,
            )
        )

    async def set_orden_imagen(self, imagen_id: UUID, orden: int) -> None:
        await self._session.execute(
            self._scope(
                update(ProductoImagenModel).where(ProductoImagenModel.id == imagen_id),
                ProductoImagenModel,
            ).values(orden=orden)
        )

    async def clear_imagen_principal(self, producto_id: UUID) -> None:
        await self._session.execute(
            self._scope(
                update(ProductoImagenModel).where(
                    ProductoImagenModel.producto_id == producto_id
                ),
                ProductoImagenModel,
            ).values(es_principal=False)
        )

    # ── variantes ──
    async def add_variante(self, variante: ProductoVariante) -> None:
        self._session.add(ProductoVarianteModel(
            id=variante.id, tenant_id=variante.tenant_id, producto_id=variante.producto_id,
            sku_variante=variante.sku_variante, atributos=variante.atributos,
            activa=variante.activa,
        ))
        await self._session.flush()

    async def get_variante(self, variante_id: UUID) -> ProductoVariante | None:
        m = await self._session.get(ProductoVarianteModel, variante_id)
        return _variante(m) if m is not None else None

    async def update_variante(self, variante: ProductoVariante) -> None:
        await self._session.merge(ProductoVarianteModel(
            id=variante.id, tenant_id=variante.tenant_id, producto_id=variante.producto_id,
            sku_variante=variante.sku_variante, atributos=variante.atributos,
            activa=variante.activa,
        ))
        await self._session.flush()

    async def list_variantes(self, producto_id: UUID) -> list[ProductoVariante]:
        stmt = self._scope(
            select(ProductoVarianteModel).where(
                ProductoVarianteModel.producto_id == producto_id
            ),
            ProductoVarianteModel,
        )
        return [_variante(m) for m in (await self._session.execute(stmt)).scalars()]

    # ── relaciones ──
    async def add_relacion(self, relacion: ProductoRelacion) -> None:
        self._session.add(ProductoRelacionModel(
            id=relacion.id, tenant_id=relacion.tenant_id, producto_id=relacion.producto_id,
            producto_relacionado_id=relacion.producto_relacionado_id, tipo=relacion.tipo,
            orden=relacion.orden,
        ))
        await self._session.flush()

    async def get_relacion(self, relacion_id: UUID) -> ProductoRelacion | None:
        m = await self._session.get(ProductoRelacionModel, relacion_id)
        if m is None:
            return None
        return ProductoRelacion(
            id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id,
            producto_relacionado_id=m.producto_relacionado_id, tipo=m.tipo, orden=m.orden,
        )

    async def delete_relacion(self, relacion_id: UUID) -> None:
        await self._session.execute(
            self._scope(
                delete(ProductoRelacionModel).where(
                    ProductoRelacionModel.id == relacion_id
                ),
                ProductoRelacionModel,
            )
        )

    async def list_relacionados(
        self, producto_id: UUID, tipo: str | None = None
    ) -> list[Producto]:
        rel = select(ProductoRelacionModel.producto_relacionado_id).where(
            ProductoRelacionModel.producto_id == producto_id
        )
        if tipo is not None:
            rel = rel.where(ProductoRelacionModel.tipo == tipo)
        if self._tenant_id is not None:
            rel = rel.where(ProductoRelacionModel.tenant_id == self._tenant_id)
        stmt = self._scope(select(ProductoModel).where(ProductoModel.id.in_(rel)))
        return [_producto(m) for m in (await self._session.execute(stmt)).scalars()]

    # ── etiquetas (asociación N:M) ──
    async def set_etiquetas(self, producto_id: UUID, etiqueta_ids: list[UUID]) -> None:
        await self._session.execute(
            self._scope(
                delete(ProductoEtiquetaModel).where(
                    ProductoEtiquetaModel.producto_id == producto_id
                ),
                ProductoEtiquetaModel,
            )
        )
        for etiqueta_id in etiqueta_ids:
            self._session.add(ProductoEtiquetaModel(
                tenant_id=self._tenant_id, producto_id=producto_id, etiqueta_id=etiqueta_id,
            ))
        await self._session.flush()

    async def list_etiquetas(self, producto_id: UUID) -> list[Etiqueta]:
        stmt = (
            select(EtiquetaModel)
            .join(
                ProductoEtiquetaModel,
                ProductoEtiquetaModel.etiqueta_id == EtiquetaModel.id,
            )
            .where(ProductoEtiquetaModel.producto_id == producto_id)
        )
        if self._tenant_id is not None:
            stmt = stmt.where(EtiquetaModel.tenant_id == self._tenant_id)
        return [_etiqueta(m) for m in (await self._session.execute(stmt)).scalars()]
