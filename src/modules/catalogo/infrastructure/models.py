"""Modelos SQLAlchemy del módulo catálogo (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    Computed,
    DateTime,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    Base,
    TenantMixin,
    UUIDPKMixin,
)

# Expresión del tsvector (full-text en español): nombre + descripcion_corta + descripcion.
_TSVECTOR_EXPR = (
    "to_tsvector('spanish', "
    "coalesce(nombre,'') || ' ' || coalesce(descripcion_corta,'') || ' ' "
    "|| coalesce(descripcion,''))"
)


class CategoriaModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "categorias"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)
    parent_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    descripcion: Mapped[str | None] = mapped_column(String, nullable=True)
    imagen_url: Mapped[str | None] = mapped_column(String, nullable=True)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        UniqueConstraint("tenant_id", "slug", name="uq_categorias_tenant_slug"),
    )


class MarcaModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "marcas"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String, nullable=True)
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        UniqueConstraint("tenant_id", "slug", name="uq_marcas_tenant_slug"),
    )


class ProductoModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "productos"

    sku: Mapped[str] = mapped_column(String, nullable=False)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    descripcion_corta: Mapped[str | None] = mapped_column(String, nullable=True)
    categoria_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    marca_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    tipo: Mapped[str] = mapped_column(String, nullable=False, server_default="simple")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    destacado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    es_digital: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    peso: Mapped[Decimal | None] = mapped_column(Numeric(10, 3), nullable=True)
    dimensiones: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    metadatos_seo: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR, Computed(_TSVECTOR_EXPR, persisted=True), nullable=True
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    actualizado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "sku", name="uq_productos_tenant_sku"),
        UniqueConstraint("tenant_id", "slug", name="uq_productos_tenant_slug"),
    )


class ProductoVarianteModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "producto_variantes"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    sku_variante: Mapped[str] = mapped_column(String, nullable=False)
    atributos: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    activa: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "sku_variante", name="uq_variantes_tenant_sku"
        ),
    )


class ProductoImagenModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "producto_imagenes"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    url: Mapped[str] = mapped_column(String, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    es_principal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    alt_text: Mapped[str | None] = mapped_column(String, nullable=True)


class ProductoRelacionModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "producto_relaciones"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    producto_relacionado_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False
    )
    tipo: Mapped[str] = mapped_column(String, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class EtiquetaModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "etiquetas"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint("tenant_id", "slug", name="uq_etiquetas_tenant_slug"),
    )


class ProductoEtiquetaModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "producto_etiquetas"

    producto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    etiqueta_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "producto_id", "etiqueta_id", name="uq_producto_etiqueta"
        ),
    )
