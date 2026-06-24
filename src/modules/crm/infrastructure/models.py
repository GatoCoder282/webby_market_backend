"""Modelos SQLAlchemy del módulo CRM (capa infrastructure).

Bloque A: ClienteModel. Las tablas de direcciones/contactos/segmentos se crean en
la migración 0002 y sus modelos se agregan en el Bloque B.
"""

from __future__ import annotations

from datetime import datetime

from uuid import UUID

from sqlalchemy import Boolean, DateTime, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from src.shared.infrastructure.persistence.base_model import (
    Base,
    TenantMixin,
    UUIDPKMixin,
)


class ClienteModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "clientes"

    codigo_cliente: Mapped[str] = mapped_column(String, nullable=False)
    tipo: Mapped[str] = mapped_column(String, nullable=False, server_default="publico")
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    apellido: Mapped[str | None] = mapped_column(String, nullable=True)
    razon_social: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    telefono: Mapped[str | None] = mapped_column(String, nullable=True)
    whatsapp: Mapped[str | None] = mapped_column(String, nullable=True)
    nit_ci: Mapped[str | None] = mapped_column(String, nullable=True)
    profesion: Mapped[str | None] = mapped_column(String, nullable=True)
    titulo: Mapped[str | None] = mapped_column(String, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)
    origen: Mapped[str | None] = mapped_column(String, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "codigo_cliente", name="uq_clientes_tenant_codigo"),
    )


class ClienteDireccionModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "cliente_direcciones"

    cliente_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    nombre: Mapped[str | None] = mapped_column(String, nullable=True)
    direccion_completa: Mapped[str] = mapped_column(String, nullable=False)
    ciudad: Mapped[str | None] = mapped_column(String, nullable=True)
    es_principal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )


class ClienteContactoModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "cliente_contactos"

    cliente_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    nombre: Mapped[str] = mapped_column(String, nullable=False)
    cargo: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    telefono: Mapped[str | None] = mapped_column(String, nullable=True)
    es_principal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )


class SegmentoModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "segmentos"

    nombre: Mapped[str] = mapped_column(String, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String, nullable=True)
    reglas: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class ClienteSegmentoModel(UUIDPKMixin, TenantMixin, Base):
    __tablename__ = "cliente_segmentos"

    cliente_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    segmento_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    asignado_manualmente: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
