"""auditoría en todas las tablas + listas_de_precios.tipo_cliente

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-25

Parte 3 / Bloque A:
- Agrega columnas de trazabilidad (creado_por, actualizado_por y, en tablas con
  borrado lógico, desactivado_en/desactivado_por) a todas las tablas de negocio.
  También normaliza creado_en/actualizado_en donde faltaban. Idempotente: sólo
  agrega las columnas ausentes (chequea el catálogo con el inspector).
- `tenants` queda fuera (registro raíz de plataforma, sin actor de tenant; ya
  tiene creado_en/actualizado_en).
- Agrega `listas_de_precios.tipo_cliente` (publico|profesional|null) para la
  activación manual del precio profesional.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tablas con borrado lógico (reciben además desactivado_en/desactivado_por).
SOFT_DELETE_TABLES: tuple[str, ...] = (
    "usuarios", "sucursales", "almacenes", "producto_variantes",
    "listas_de_precios", "precios", "clientes", "categorias", "marcas",
    "productos",
)

# Tablas que sólo reciben los 4 campos de auditoría (creado/actualizado _en/_por).
AUDIT_ONLY_TABLES: tuple[str, ...] = (
    "tenant_modulos", "roles", "usuario_roles", "sesiones",
    "producto_imagenes", "producto_relaciones", "etiquetas", "producto_etiquetas",
    "cliente_listas_precios", "inventario", "movimientos_inventario",
    "cliente_direcciones", "cliente_contactos", "segmentos", "cliente_segmentos",
    "pedidos", "pedido_items", "pedido_estados_historial", "ecommerce_config",
)

# Columnas de auditoría que YA existían antes de 0003 (no deben dropearse en el
# downgrade: las creó 0001/0002).
PREEXISTENTES: frozenset[tuple[str, str]] = frozenset({
    ("usuarios", "creado_en"), ("usuarios", "creado_por"),
    ("movimientos_inventario", "creado_en"),
    ("clientes", "creado_en"),
    ("pedidos", "creado_en"), ("pedidos", "actualizado_en"),
    ("pedido_estados_historial", "creado_en"),
    ("sesiones", "creado_en"),
    ("productos", "creado_en"), ("productos", "actualizado_en"),
})

_AUDIT_COLS = ("creado_en", "actualizado_en", "creado_por", "actualizado_por")
_SOFT_COLS = ("desactivado_en", "desactivado_por")


def _existing_columns(table: str) -> set[str]:
    insp = sa.inspect(op.get_bind())
    return {c["name"] for c in insp.get_columns(table)}


def _column_def(name: str) -> sa.Column:
    if name == "creado_en":
        return sa.Column(
            "creado_en", sa.DateTime(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        )
    if name == "actualizado_en":
        return sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True)
    # creado_por / actualizado_por / desactivado_por → UUID plano (sin FK, ver AuditMixin)
    if name.endswith("_por"):
        return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=True)
    # desactivado_en
    return sa.Column(name, sa.DateTime(timezone=True), nullable=True)


def _add_missing(table: str, columns: tuple[str, ...]) -> None:
    existing = _existing_columns(table)
    for col in columns:
        if col not in existing:
            op.add_column(table, _column_def(col))


def upgrade() -> None:
    for table in AUDIT_ONLY_TABLES:
        _add_missing(table, _AUDIT_COLS)
    for table in SOFT_DELETE_TABLES:
        _add_missing(table, _AUDIT_COLS + _SOFT_COLS)

    op.add_column(
        "listas_de_precios", sa.Column("tipo_cliente", sa.String(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("listas_de_precios", "tipo_cliente")

    def _drop(table: str, columns: tuple[str, ...]) -> None:
        existing = _existing_columns(table)
        for col in columns:
            if col in existing and (table, col) not in PREEXISTENTES:
                op.drop_column(table, col)

    for table in SOFT_DELETE_TABLES:
        _drop(table, _AUDIT_COLS + _SOFT_COLS)
    for table in AUDIT_ONLY_TABLES:
        _drop(table, _AUDIT_COLS)
