"""ecommerce: cuentas globales + carritos + tokens (reset staff / verificación web)

Revision ID: 0004
Revises: 0003
Create Date: 2026-06-25

Parte 3 / Bloques B+C:
- `password_reset_tokens` (staff, tenant-scoped + RLS): recuperación de contraseña.
- `cuentas_clientes_web` (GLOBAL, sin tenant_id ni RLS): identidad única del cliente
  final en todo Webby. Su aislamiento lo garantizan los endpoints (sólo la cuenta
  autenticada).
- `tokens_cuenta_web` (GLOBAL): verificación de email y reset de password de la cuenta web.
- `carritos` (tenant-scoped + RLS): un carrito por (tienda, cuenta/sesión).
- `clientes.cuenta_cliente_id`: vincula el Cliente de un tenant con la cuenta global.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tablas tenant-scoped nuevas (reciben índice por tenant_id + RLS FORCE).
TABLAS_RLS: tuple[str, ...] = ("password_reset_tokens", "carritos")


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


def _audit_cols() -> list[sa.Column]:
    return [
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("creado_por", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actualizado_por", postgresql.UUID(as_uuid=True), nullable=True),
    ]


def upgrade() -> None:
    # ─── password_reset_tokens (staff, tenant-scoped) ───
    op.create_table(
        "password_reset_tokens", _pk(), _tenant(),
        sa.Column(
            "usuario_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado", sa.Boolean(), nullable=False, server_default=sa.false()),
        *_audit_cols(),
    )
    op.create_index(
        "ix_password_reset_tokens_hash", "password_reset_tokens", ["token_hash"]
    )

    # ─── cuentas_clientes_web (GLOBAL, sin tenant_id ni RLS) ───
    op.create_table(
        "cuentas_clientes_web", _pk(),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=True),
        sa.Column("verificado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("nombre", sa.String(), nullable=True),
        sa.Column("telefono", sa.String(), nullable=True),
        sa.Column("ultimo_login", sa.DateTime(timezone=True), nullable=True),
        sa.Column("proveedor_oauth", sa.String(), nullable=True),
        sa.Column("oauth_id", sa.String(), nullable=True),
        sa.Column("tipo_declarado", sa.String(), nullable=True),
        sa.Column("datos_profesionales", postgresql.JSONB(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("email", name="uq_cuentas_clientes_web_email"),
    )

    # ─── tokens_cuenta_web (GLOBAL): verificación email + reset password web ───
    op.create_table(
        "tokens_cuenta_web", _pk(),
        sa.Column(
            "cuenta_cliente_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cuentas_clientes_web.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("proposito", sa.String(), nullable=False, comment="verificacion | reset"),
        sa.Column("token_hash", sa.String(), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_tokens_cuenta_web_hash", "tokens_cuenta_web", ["token_hash"])

    # ─── carritos (tenant-scoped) ───
    op.create_table(
        "carritos", _pk(), _tenant(),
        sa.Column(
            "cuenta_cliente_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cuentas_clientes_web.id", ondelete="SET NULL"), nullable=True,
        ),
        sa.Column("session_id", sa.String(), nullable=True),
        sa.Column("items", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        *_audit_cols(),
    )

    # ─── clientes.cuenta_cliente_id (vínculo con la cuenta global) ───
    op.add_column(
        "clientes",
        sa.Column(
            "cuenta_cliente_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("cuentas_clientes_web.id", ondelete="SET NULL"), nullable=True,
        ),
    )

    # ─── Índices por tenant_id + RLS en las tablas tenant-scoped ───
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
    for tabla in TABLAS_RLS:
        op.execute(f"DROP POLICY IF EXISTS tenant_isolation ON {tabla}")

    op.drop_column("clientes", "cuenta_cliente_id")
    op.drop_table("carritos")
    op.drop_index("ix_tokens_cuenta_web_hash", table_name="tokens_cuenta_web")
    op.drop_table("tokens_cuenta_web")
    op.drop_table("cuentas_clientes_web")
    op.drop_index("ix_password_reset_tokens_hash", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")
