"""Matriz de roles (Parte 3, A3): PUT /usuarios/{id}/roles y restricciones de vendedor."""

from __future__ import annotations

from uuid import uuid4

from src.modules.usuarios.domain.entities import Rol, Usuario, UsuarioRol
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher
from tests.integration.conftest import requires_db

pytestmark = requires_db


async def _crear_vendedor(factory, tenant_id, email="vend@x.com"):  # noqa: ANN001
    hasher = BcryptPasswordHasher()
    async with SqlAlchemyUnitOfWork(factory) as uow:
        await uow.set_tenant(tenant_id)
        rol = await uow.roles.get_by_nombre("vendedor")
        if rol is None:
            rol = Rol(tenant_id=tenant_id, nombre="vendedor", es_sistema=True)
            await uow.roles.add(rol)
        usuario = Usuario(
            tenant_id=tenant_id, email=email,
            password_hash=hasher.hash("password123"), nombre="Vend",
        )
        await uow.usuarios.add(usuario)
        await uow.roles.asignar_a_usuario(
            UsuarioRol(tenant_id=tenant_id, usuario_id=usuario.id, rol_id=rol.id)
        )
        await uow.commit()
        return usuario.id


async def _token(client, slug, email, password="password123"):  # noqa: ANN001
    resp = await client.post(
        "/auth/login",
        json={"tenant_slug": slug, "email": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


async def test_admin_asigna_roles_a_usuario(client, seed_tenant, test_session_factory):  # noqa: ANN001
    tenant, _ = await seed_tenant("roles-a", "admin@a.com", "password123")
    vend_id = await _crear_vendedor(test_session_factory, tenant.id)
    admin_token = await _token(client, "roles-a", "admin@a.com")

    resp = await client.put(
        f"/usuarios/{vend_id}/roles",
        json={"roles": ["admin"]},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["roles"] == ["admin"]

    # Tras cambiar el rol y re-loguear, el vendedor ahora es admin.
    nuevo = await _token(client, "roles-a", "vend@x.com")
    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {nuevo}"})
    assert me.json()["roles"] == ["admin"]


async def test_admin_asigna_rol_inexistente_404(client, seed_tenant, test_session_factory):  # noqa: ANN001
    tenant, _ = await seed_tenant("roles-b", "admin@b.com", "password123")
    vend_id = await _crear_vendedor(test_session_factory, tenant.id)
    admin_token = await _token(client, "roles-b", "admin@b.com")

    resp = await client.put(
        f"/usuarios/{vend_id}/roles",
        json={"roles": ["bodeguero"]},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404, resp.text


async def test_vendedor_no_puede_asignar_roles(client, seed_tenant, test_session_factory):  # noqa: ANN001
    tenant, _ = await seed_tenant("roles-c", "admin@c.com", "password123")
    await _crear_vendedor(test_session_factory, tenant.id)
    vend_token = await _token(client, "roles-c", "vend@x.com")

    resp = await client.put(
        f"/usuarios/{uuid4()}/roles",
        json={"roles": ["admin"]},
        headers={"Authorization": f"Bearer {vend_token}"},
    )
    assert resp.status_code == 403


async def test_vendedor_no_puede_cancelar_pedido(client, seed_tenant, test_session_factory):  # noqa: ANN001
    tenant, _ = await seed_tenant("roles-d", "admin@d.com", "password123")
    await _crear_vendedor(test_session_factory, tenant.id)
    vend_token = await _token(client, "roles-d", "vend@x.com")

    # require_admin corre antes del cuerpo → 403 aunque el pedido no exista.
    resp = await client.post(
        f"/pedidos/{uuid4()}/cancelar",
        json={"motivo": "x"},
        headers={"Authorization": f"Bearer {vend_token}"},
    )
    assert resp.status_code == 403
