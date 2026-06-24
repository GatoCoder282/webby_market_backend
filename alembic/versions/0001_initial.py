"""initial: núcleo tenant + usuarios/acceso + catálogo mínimo + RLS

Revision ID: 0001
Revises:
Create Date: 2026-06-19

Alcance Parte 1 (ver spec):
- Núcleo tenant: tenants, tenant_modulos
- Usuarios y acceso: usuarios, roles, usuario_roles, sesiones
- Catálogo mínimo: categorias, marcas, productos
El resto de los grupos prioritarios (inventario, precios, CRM, pedidos, e-commerce)
se agregan en migraciones de la Parte 2.

Multi-tenancy: todas las tablas con tenant_id activan RLS + FORCE RLS, con políticas
que filtran por current_setting('app.current_tenant'). La tabla `tenants` (raíz) NO
lleva RLS para permitir resolver el tenant por slug durante el login.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tablas tenant-scoped (con tenant_id) sobre las que se aplica RLS.
TENANT_TABLES: tuple[str, ...] = (
    "tenant_modulos",
    "usuarios",
    "roles",
    "usuario_roles",
    "sesiones",
    "categorias",
    "marcas",
    "productos",
)


def _uuid_pk() -> sa.Column:
    return sa.Column(
        "id",
        postgresql.UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )


def _tenant_fk() -> sa.Column:
    return sa.Column(
        "tenant_id",
        postgresql.UUID(as_uuid=True),
        sa.ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )


def upgrade() -> None:
    # ─── tenants (raíz, sin RLS) ───
    op.create_table(
        "tenants",
        _uuid_pk(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("plan", sa.String(), nullable=False, server_default="free"),
        sa.Column("estado", sa.String(), nullable=False, server_default="trial"),
        sa.Column("configuracion", postgresql.JSONB(), nullable=True),
        sa.Column("fecha_vencimiento_plan", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("slug", name="uq_tenants_slug"),
    )

    # ─── tenant_modulos ───
    op.create_table(
        "tenant_modulos",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("modulo", sa.String(), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("configuracion", postgresql.JSONB(), nullable=True),
        sa.Column(
            "fecha_activacion",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint(
            "tenant_id", "modulo", name="uq_tenant_modulos_tenant_modulo"
        ),
    )

    # ─── usuarios ───
    op.create_table(
        "usuarios",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("apellido", sa.String(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("ultimo_login", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creado_por",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("tenant_id", "email", name="uq_usuarios_tenant_email"),
    )

    # ─── roles ───
    op.create_table(
        "roles",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("es_sistema", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "permisos", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")
        ),
        sa.UniqueConstraint("tenant_id", "nombre", name="uq_roles_tenant_nombre"),
    )

    # ─── usuario_roles ───
    op.create_table(
        "usuario_roles",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "rol_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sucursal_id", postgresql.UUID(as_uuid=True), nullable=True),
    )

    # ─── sesiones ───
    op.create_table(
        "sesiones",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column(
            "usuario_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("refresh_token_hash", sa.String(), nullable=False),
        sa.Column("ip", sa.String(), nullable=True),
        sa.Column("user_agent", sa.String(), nullable=True),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revocado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_sesiones_refresh_token_hash", "sesiones", ["refresh_token_hash"]
    )

    # ─── categorias ───
    op.create_table(
        "categorias",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column(
            "parent_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("categorias.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("descripcion", sa.String(), nullable=True),
        sa.Column("imagen_url", sa.String(), nullable=True),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_categorias_tenant_slug"),
    )

    # ─── marcas ───
    op.create_table(
        "marcas",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("logo_url", sa.String(), nullable=True),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_marcas_tenant_slug"),
    )

    # ─── productos ───
    op.create_table(
        "productos",
        _uuid_pk(),
        _tenant_fk(),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("nombre", sa.String(), nullable=False),
        sa.Column("slug", sa.String(), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("descripcion_corta", sa.String(), nullable=True),
        sa.Column(
            "categoria_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("categorias.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "marca_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("marcas.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("tipo", sa.String(), nullable=False, server_default="simple"),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("destacado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("es_digital", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("tenant_id", "sku", name="uq_productos_tenant_sku"),
        sa.UniqueConstraint("tenant_id", "slug", name="uq_productos_tenant_slug"),
    )

    # Índices por tenant_id (acelera el filtro de aplicación).
    for table in TENANT_TABLES:
        op.create_index(f"ix_{table}_tenant_id", table, ["tenant_id"])

    # ─── Row-Level Security ───
    # FORCE RLS hace que el aislamiento aplique incluso al dueño de las tablas.
    # El rol de la app NO debe ser superusuario (un superusuario siempre salta RLS).
    # current_setting(..., true) -> missing_ok: si el tenant no está seteado devuelve
    # NULL y la comparación falla (deny por defecto).
    for table in TENANT_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY tenant_isolation ON {table}
            USING (tenant_id = current_setting('app.current_tenant', true)::uuid)
            WITH CHECK (tenant_id = current_setting('app.current_tenant', true)::uuid)
            """
        )


def downgrade() -> None:
    for table in TENANT_TABLES:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {table}")

    op.drop_table("productos")
    op.drop_table("marcas")
    op.drop_table("categorias")
    op.drop_index("ix_sesiones_refresh_token_hash", table_name="sesiones")
    op.drop_table("sesiones")
    op.drop_table("usuario_roles")
    op.drop_table("roles")
    op.drop_table("usuarios")
    op.drop_table("tenant_modulos")
    op.drop_table("tenants")
