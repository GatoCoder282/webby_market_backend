"""Base declarativa de SQLAlchemy + mixins (capa infrastructure).

Convenciones multi-tenant de la spec:
- PK siempre UUID (no autoincremental) → evita enumeración entre tenants.
- Toda tabla de negocio incluye `tenant_id` (UUID).
- Los índices únicos son COMPUESTOS con tenant_id (se definen en cada modelo).

Auditoría (Parte 3): `AuditMixin` aporta los campos de trazabilidad
(creado/actualizado, _en/_por). Los campos `*_por` se poblan automáticamente con
el usuario autenticado vía el listener de `audit.py`, sin que cada use case tenga
que pasar el `usuario_id`. `SoftDeleteMixin` agrega los campos de desactivación
para las tablas con borrado lógico.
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


class AuditMixin(TimestampMixin):
    """Trazabilidad: timestamps + actor (quién creó / actualizó).

    `creado_por` / `actualizado_por` se poblan automáticamente desde
    `session.info['actor_id']` (el usuario autenticado) en el listener de
    `audit.py`. Son UUID planos, sin FK formal a `usuarios.id`, por consistencia
    con el resto del esquema (p. ej. `movimientos_inventario.usuario_id`) y para
    no añadir restricciones cruzadas hacia `usuarios` en cada tabla. La integridad
    se mantiene a nivel de aplicación.
    """

    creado_por: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    actualizado_por: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )


class SoftDeleteMixin:
    """Campos de borrado lógico para tablas con `activo`/`activa`.

    No se pueblan en el listener: la desactivación es una acción de negocio
    explícita; el use case correspondiente setea `desactivado_en`/`desactivado_por`.
    """

    desactivado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    desactivado_por: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
