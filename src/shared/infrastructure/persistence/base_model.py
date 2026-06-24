"""Base declarativa de SQLAlchemy + mixins (capa infrastructure).

Convenciones multi-tenant de la spec:
- PK siempre UUID (no autoincremental) → evita enumeración entre tenants.
- Toda tabla de negocio incluye `tenant_id` (UUID).
- Los índices únicos son COMPUESTOS con tenant_id (se definen en cada modelo).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base declarativa. Todos los modelos comparten esta metadata."""


class UUIDPKMixin:
    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        server_default=func.gen_random_uuid(),  # PostgreSQL 13+ (built-in)
    )


class TenantMixin:
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False, index=True
    )


class TimestampMixin:
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    actualizado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, onupdate=func.now()
    )
