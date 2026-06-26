"""Auditoría automática: creado_por / actualizado_por (Parte 3, A1).

Verifica que el listener `before_flush` estampa el actor (session.info['actor_id'],
que el UoW toma de set_actor o del ContextVar) en inserts y updates, y que un
update NO borra el creado_por original.
"""

from __future__ import annotations

import pytest
from sqlalchemy import text

from src.modules.catalogo.domain.entities import Producto
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from tests.integration.conftest import requires_db

pytestmark = [requires_db, pytest.mark.asyncio]


async def _leer_audit(uow: SqlAlchemyUnitOfWork, producto_id):  # noqa: ANN001
    row = (
        await uow.session.execute(
            text(
                "SELECT creado_por, actualizado_por FROM productos WHERE id = :i"
            ),
            {"i": str(producto_id)},
        )
    ).first()
    return row.creado_por, row.actualizado_por


async def test_creado_y_actualizado_por_se_pueblan_con_el_actor(
    seed_tenant, test_session_factory
):
    tenant, autor = await seed_tenant("audit-bo", "autor@audit.bo", "Secret123456")
    _, editor = await seed_tenant_extra(
        test_session_factory, tenant, "editor@audit.bo"
    )

    # INSERT con actor=autor → creado_por = autor, actualizado_por = None.
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        await uow.set_actor(autor.id)
        prod = Producto(tenant_id=tenant.id, sku="AUD-1", nombre="Crema", slug="aud-1")
        await uow.productos.add(prod)
        await uow.commit()
        prod_id = prod.id

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        creado_por, actualizado_por = await _leer_audit(uow, prod_id)
    assert creado_por == autor.id
    assert actualizado_por is None

    # UPDATE con actor=editor → actualizado_por = editor, creado_por intacto (autor).
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        await uow.set_actor(editor.id)
        prod = await uow.productos.get_by_id(prod_id)
        prod.nombre = "Crema Hidratante"
        await uow.productos.update(prod)
        await uow.commit()

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        creado_por, actualizado_por = await _leer_audit(uow, prod_id)
    assert creado_por == autor.id, "el update no debe borrar el creado_por original"
    assert actualizado_por == editor.id


async def test_sin_actor_no_estampa(seed_tenant, test_session_factory):
    tenant, _ = await seed_tenant("audit2-bo", "x@audit2.bo", "Secret123456")
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)  # sin set_actor ni ContextVar
        prod = Producto(tenant_id=tenant.id, sku="AUD-2", nombre="Serum", slug="aud-2")
        await uow.productos.add(prod)
        await uow.commit()
        prod_id = prod.id

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        creado_por, _ = await _leer_audit(uow, prod_id)
    assert creado_por is None


async def seed_tenant_extra(test_session_factory, tenant, email):  # noqa: ANN001
    """Crea un segundo usuario en el mismo tenant (para distinguir autor vs editor)."""
    from src.modules.usuarios.domain.entities import Usuario
    from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher

    hasher = BcryptPasswordHasher()
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        await uow.set_tenant(tenant.id)
        usuario = Usuario(
            tenant_id=tenant.id, email=email,
            password_hash=hasher.hash("Secret123456"), nombre="Editor",
        )
        await uow.usuarios.add(usuario)
        await uow.commit()
        return tenant, usuario
