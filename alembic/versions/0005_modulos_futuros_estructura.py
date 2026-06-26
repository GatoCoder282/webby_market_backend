"""módulos futuros (solo estructura): puntos, agente, descuentos, atributos, páginas CMS

Revision ID: 0005
Revises: 0004
Create Date: 2026-06-26

Parte 3 / Bloque D: crea las tablas de los módulos que NO se implementan en esta
iteración pero cuya estructura queda lista en el modelo de datos para no requerir
migraciones destructivas después (decisión confirmada: "crear todas"). Sin lógica
de negocio: tablas + RLS. Amplía `ecommerce_config` con los campos de storefront
del DBML v2 + FK a `agente_config`.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLAS_RLS: tuple[str, ...] = (
    "puntos_config",
    "puntos_cliente",
    "puntos_movimientos",
    "agente_config",
    "agente_conversaciones",
    "agente_mensajes",
    "descuentos",
    "producto_atributos",
    "ecommerce_paginas",
)

# Columnas de storefront que se agregan a ecommerce_config (DBML v2).
ECOMMERCE_CONFIG_COLS = (
    ("dominio_custom", sa.String()),
    ("tema", sa.String()),
    ("colores", postgresql.JSONB()),
    ("logo_url", sa.String()),
    ("banner_url", sa.String()),
    ("whatsapp_mensaje_consulta_template", sa.Text()),
    ("metadatos_seo", postgresql.JSONB()),
)


def _pk() -> sa.Column:
    return sa.Column(
        "id", postgresql.UUID(as_uuid=True), primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )


def _tenant() -> sa.Column:
    return sa.Column(
        "tenant_id", postgresql.UUID(as_uuid=True),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False,
    )


def _creado() -> sa.Column:
    return sa.Column(
        "creado_en", sa.DateTime(timezone=True), nullable=False,
        server_default=sa.text("now()"),
    )


def upgrade() -> None:
    # ─── Programa de puntos ───
    op.create_table(
        "puntos_config", _pk(), _tenant(),
        sa.Column("puntos_por_boliviano", sa.Numeric(10, 4), nullable=False, server_default="0.1"),
        sa.Column("valor_punto_en_bolivianos", sa.Numeric(10, 4), nullable=False, server_default="0.1"),
        sa.Column("reglas_fidelidad", postgresql.JSONB(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("tenant_id", name="uq_puntos_config_tenant"),
    )
    op.create_table(
        "puntos_cliente", _pk(), _tenant(),
        sa.Column("cliente_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("saldo_actual", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("tenant_id", "cliente_id", name="uq_puntos_cliente_tenant_cliente"),
    )
    op.create_table(
        "puntos_movimientos", _pk(), _tenant(),
        sa.Column("cliente_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("puntos", sa.Integer(), nullable=False),
        sa.Column("referencia_tipo", sa.String(), nullable=True),
        sa.Column("referencia_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("descripcion", sa.String(), nullable=True),
        _creado(),
    )

    # ─── Agente IA (interoperabilidad WhatsApp) ───
    op.create_table(
        "agente_config", _pk(), _tenant(),
        sa.Column("numero_whatsapp", sa.String(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("modelo_ia", sa.String(), nullable=True),
        sa.Column("instrucciones_sistema", sa.Text(), nullable=True),
        sa.Column("puede_crear_pedidos", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("puede_modificar_catalogo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("puede_consultar_stock", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("webhook_url", sa.String(), nullable=True),
        sa.UniqueConstraint("tenant_id", name="uq_agente_config_tenant"),
    )
    op.create_table(
        "agente_conversaciones", _pk(), _tenant(),
        sa.Column("numero_cliente", sa.String(), nullable=False),
        sa.Column("cliente_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("canal", sa.String(), nullable=False, server_default="whatsapp"),
        sa.Column("estado", sa.String(), nullable=False, server_default="activa"),
        sa.Column("contexto", postgresql.JSONB(), nullable=True),
        _creado(),
    )
    op.create_table(
        "agente_mensajes", _pk(), _tenant(),
        sa.Column(
            "conversacion_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("agente_conversaciones.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("rol", sa.String(), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("metadata_json", postgresql.JSONB(), nullable=True),
        _creado(),
    )

    # ─── Descuentos / atributos / CMS ───
    op.create_table(
        "descuentos", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("valor", sa.Numeric(12, 2), nullable=False),
        sa.Column("aplica_a", sa.String(), nullable=False),
        sa.Column("condiciones", postgresql.JSONB(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valido_desde", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valido_hasta", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "producto_atributos", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("valores", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    op.create_table(
        "ecommerce_paginas", _pk(), _tenant(),
        sa.Column("titulo", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("contenido_html", sa.Text(), nullable=True),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("orden_menu", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_ecommerce_paginas_tenant_slug"),
    )

    # ─── Ampliar ecommerce_config (storefront) + FK a agente_config ───
    for nombre, tipo in ECOMMERCE_CONFIG_COLS:
        op.add_column("ecommerce_config", sa.Column(nombre, tipo, nullable=True))
    op.add_column(
        "ecommerce_config",
        sa.Column(
            "agente_config_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("agente_config.id", ondelete="SET NULL"), nullable=True,
        ),
    )

    # ─── Índices por tenant_id + RLS ───
    for tabla in TABLAS_RLS:
        op.create_index(f"ix_{tabla}_tenant_id", tabla, ["tenant_id"])
        op.execute(f"ALTER TABLE {tabla} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {tabla} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON {tabla}
            USING (tenant_id = current_setting('app.current_tenant', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant', true)::uuid)
            """
        )


def downgrade() -> None:
    op.drop_column("ecommerce_config", "agente_config_id")
    for nombre, _ in ECOMMERCE_CONFIG_COLS:
        op.drop_column("ecommerce_config", nombre)

    for tabla in TABLAS_RLS:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {tabla}")

    op.drop_table("ecommerce_paginas")
    op.drop_table("producto_atributos")
    op.drop_table("descuentos")
    op.drop_table("agente_mensajes")
    op.drop_table("agente_conversaciones")
    op.drop_table("agente_config")
    op.drop_table("puntos_movimientos")
    op.drop_table("puntos_cliente")
    op.drop_table("puntos_config")
