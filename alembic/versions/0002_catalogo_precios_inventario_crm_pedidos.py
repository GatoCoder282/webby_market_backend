"""catalogo (detalle) + precios + inventario + crm + pedidos + organizacion

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-20

Crea todas las tablas de la Parte 2 y amplía `productos` (peso, dimensiones,
metadatos_seo + search_vector full-text con índice GIN). RLS FORCE + policy
tenant_isolation en cada tabla nueva (mismo patrón que 0001).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NUEVAS_TABLAS: tuple[str, ...] = (
    "sucursales",
    "almacenes",
    "producto_variantes",
    "producto_imagenes",
    "producto_relaciones",
    "etiquetas",
    "producto_etiquetas",
    "listas_de_precios",
    "precios",
    "cliente_listas_precios",
    "inventario",
    "movimientos_inventario",
    "clientes",
    "cliente_direcciones",
    "cliente_contactos",
    "segmentos",
    "cliente_segmentos",
    "pedidos",
    "pedido_items",
    "pedido_estados_historial",
    "ecommerce_config",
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


def _uuid(name: str, fk: str | None = None, nullable: bool = True, ondelete: str = "SET NULL") -> sa.Column:
    args = [postgresql.UUID(as_uuid=True)]
    if fk:
        args.append(sa.ForeignKey(fk, ondelete=ondelete))
    return sa.Column(name, *args, nullable=nullable)


def upgrade() -> None:
    # ─── Ampliar productos + full-text search ───
    op.add_column("productos", sa.Column("peso", sa.Numeric(10, 3), nullable=True))
    op.add_column("productos", sa.Column("dimensiones", postgresql.JSONB(), nullable=True))
    op.add_column("productos", sa.Column("metadatos_seo", postgresql.JSONB(), nullable=True))
    op.execute(
        "ALTER TABLE productos ADD COLUMN search_vector tsvector "
        "GENERATED ALWAYS AS ("
        "to_tsvector('spanish', coalesce(nombre,'') || ' ' || "
        "coalesce(descripcion_corta,'') || ' ' || coalesce(descripcion,''))"
        ") STORED"
    )
    op.create_index(
        "ix_productos_search_vector", "productos", ["search_vector"],
        postgresql_using="gin",
    )

    # ─── organizacion ───
    op.create_table(
        "sucursales", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("direccion", sa.String(), nullable=True),
        sa.Column("ciudad", sa.String(), nullable=True),
        sa.Column("telefono", sa.String(), nullable=True),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("es_principal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("configuracion", postgresql.JSONB(), nullable=True),
    )
    op.create_table(
        "almacenes", _pk(), _tenant(),
        _uuid("sucursal_id", "sucursales.id", nullable=False, ondelete="CASCADE"),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("descripcion", sa.String(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )

    # ─── catálogo (detalle) ───
    op.create_table(
        "producto_variantes", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        sa.Column("sku_variante", sa.String(), nullable=False),
        sa.Column("atributos", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tenant_id", "sku_variante", name="uq_variantes_tenant_sku"),
    )
    op.create_table(
        "producto_imagenes", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        sa.Column("url", sa.String(), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("es_principal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("alt_text", sa.String(), nullable=True),
    )
    op.create_table(
        "producto_relaciones", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        _uuid("producto_relacionado_id", "productos.id", nullable=False, ondelete="CASCADE"),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_table(
        "etiquetas", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_etiquetas_tenant_slug"),
    )
    op.create_table(
        "producto_etiquetas", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        _uuid("etiqueta_id", "etiquetas.id", nullable=False, ondelete="CASCADE"),
        sa.UniqueConstraint(
            "tenant_id", "producto_id", "etiqueta_id", name="uq_producto_etiqueta"
        ),
    )

    # ─── precios ───
    op.create_table(
        "listas_de_precios", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("es_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("moneda", sa.String(), nullable=False, server_default="BOB"),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tenant_id", "nombre", name="uq_listas_tenant_nombre"),
    )
    op.create_table(
        "precios", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        _uuid("variante_id", "producto_variantes.id", nullable=True, ondelete="CASCADE"),
        _uuid("lista_precios_id", "listas_de_precios.id", nullable=False, ondelete="CASCADE"),
        sa.Column("precio", sa.Numeric(12, 2), nullable=False),
        sa.Column("precio_comparacion", sa.Numeric(12, 2), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valido_desde", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valido_hasta", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "cliente_listas_precios", _pk(), _tenant(),
        _uuid("cliente_id", nullable=False),
        _uuid("lista_precios_id", "listas_de_precios.id", nullable=False, ondelete="CASCADE"),
    )

    # ─── inventario ───
    op.create_table(
        "inventario", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        _uuid("variante_id", "producto_variantes.id", nullable=True, ondelete="CASCADE"),
        _uuid("almacen_id", "almacenes.id", nullable=False, ondelete="CASCADE"),
        sa.Column("stock_actual", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stock_reservado", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stock_minimo", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("stock_maximo", sa.Integer(), nullable=True),
        sa.UniqueConstraint(
            "tenant_id", "producto_id", "variante_id", "almacen_id",
            name="uq_inventario_tenant_prod_var_alm",
        ),
    )
    op.create_table(
        "movimientos_inventario", _pk(), _tenant(),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="CASCADE"),
        _uuid("variante_id", nullable=True),
        _uuid("almacen_id", "almacenes.id", nullable=False, ondelete="CASCADE"),
        sa.Column("tipo", sa.String(), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("stock_anterior", sa.Integer(), nullable=False),
        sa.Column("stock_nuevo", sa.Integer(), nullable=False),
        sa.Column("referencia_tipo", sa.String(), nullable=True),
        _uuid("referencia_id", nullable=True),
        sa.Column("motivo", sa.String(), nullable=True),
        _uuid("usuario_id", nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )

    # ─── CRM ───
    op.create_table(
        "clientes", _pk(), _tenant(),
        sa.Column("codigo_cliente", sa.String(), nullable=False),
        sa.Column("tipo", sa.String(), nullable=False, server_default="publico"),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("apellido", sa.String(), nullable=True),
        sa.Column("razon_social", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("telefono", sa.String(), nullable=True),
        sa.Column("whatsapp", sa.String(), nullable=True),
        sa.Column("nit_ci", sa.String(), nullable=True),
        sa.Column("profesion", sa.String(), nullable=True),
        sa.Column("titulo", sa.String(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("origen", sa.String(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.UniqueConstraint("tenant_id", "codigo_cliente", name="uq_clientes_tenant_codigo"),
    )
    op.create_table(
        "cliente_direcciones", _pk(), _tenant(),
        _uuid("cliente_id", "clientes.id", nullable=False, ondelete="CASCADE"),
        sa.Column("nombre", sa.String(), nullable=True),
        sa.Column("direccion_completa", sa.String(), nullable=False),
        sa.Column("ciudad", sa.String(), nullable=True),
        sa.Column("es_principal", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "cliente_contactos", _pk(), _tenant(),
        _uuid("cliente_id", "clientes.id", nullable=False, ondelete="CASCADE"),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("cargo", sa.String(), nullable=True),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("telefono", sa.String(), nullable=True),
        sa.Column("es_principal", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "segmentos", _pk(), _tenant(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("descripcion", sa.String(), nullable=True),
        sa.Column("reglas", postgresql.JSONB(), nullable=True),
    )
    op.create_table(
        "cliente_segmentos", _pk(), _tenant(),
        _uuid("cliente_id", "clientes.id", nullable=False, ondelete="CASCADE"),
        _uuid("segmento_id", "segmentos.id", nullable=False, ondelete="CASCADE"),
        sa.Column("asignado_manualmente", sa.Boolean(), nullable=False, server_default=sa.true()),
    )

    # ─── pedidos ───
    op.create_table(
        "pedidos", _pk(), _tenant(),
        sa.Column("numero_pedido", sa.String(), nullable=False),
        _uuid("cliente_id", "clientes.id", nullable=True, ondelete="SET NULL"),
        _uuid("sucursal_id", "sucursales.id", nullable=True, ondelete="SET NULL"),
        sa.Column("canal", sa.String(), nullable=False),
        sa.Column("estado", sa.String(), nullable=False, server_default="nuevo"),
        _uuid("lista_precios_id", "listas_de_precios.id", nullable=True, ondelete="SET NULL"),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("descuento_total", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("total", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("moneda", sa.String(), nullable=False, server_default="BOB"),
        sa.Column("notas_cliente", sa.Text(), nullable=True),
        sa.Column("notas_internas", sa.Text(), nullable=True),
        _uuid("usuario_vendedor_id", nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("tenant_id", "numero_pedido", name="uq_pedidos_tenant_numero"),
    )
    op.create_table(
        "pedido_items", _pk(), _tenant(),
        _uuid("pedido_id", "pedidos.id", nullable=False, ondelete="CASCADE"),
        _uuid("producto_id", "productos.id", nullable=False, ondelete="RESTRICT"),
        _uuid("variante_id", nullable=True),
        sa.Column("nombre_snapshot", sa.String(), nullable=False),
        sa.Column("precio_snapshot", sa.Numeric(12, 2), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("descuento", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
    )
    op.create_table(
        "pedido_estados_historial", _pk(), _tenant(),
        _uuid("pedido_id", "pedidos.id", nullable=False, ondelete="CASCADE"),
        sa.Column("estado_anterior", sa.String(), nullable=True),
        sa.Column("estado_nuevo", sa.String(), nullable=False),
        _uuid("usuario_id", nullable=True),
        sa.Column("notas", sa.String(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )

    # ─── e-commerce config (mínimo; Parte 3 lo amplía) ───
    op.create_table(
        "ecommerce_config", _pk(), _tenant(),
        sa.Column("whatsapp_numero", sa.String(), nullable=True),
        sa.Column("whatsapp_mensaje_pedido_template", sa.Text(), nullable=True),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tenant_id", name="uq_ecommerce_config_tenant"),
    )

    # ─── Índices por tenant_id + RLS en cada tabla nueva ───
    for tabla in NUEVAS_TABLAS:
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
    for tabla in NUEVAS_TABLAS:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {tabla}")

    for tabla in reversed(NUEVAS_TABLAS):
        op.drop_table(tabla)

    op.drop_index("ix_productos_search_vector", table_name="productos")
    op.drop_column("productos", "search_vector")
    op.drop_column("productos", "metadatos_seo")
    op.drop_column("productos", "dimensiones")
    op.drop_column("productos", "peso")
