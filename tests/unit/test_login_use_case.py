"""Test unitario del LoginUseCase usando fakes de los ports (capa application, sin DB).

Demuestra que los use cases son testeables sin infraestructura gracias a la
Inversión de Dependencias.
"""

from __future__ import annotations

from uuid import UUID

import pytest

from src.modules.tenants.domain.entities import Tenant
from src.modules.usuarios.application.use_cases import LoginUseCase
from src.modules.usuarios.domain.entities import Rol, Usuario, UsuarioRol
from src.shared.domain.exceptions import AuthenticationError


# ─── Fakes (in-memory) de los ports ───
class FakeTenantRepo:
    def __init__(self) -> None:
        self._by_slug: dict[str, Tenant] = {}
        self._by_id: dict[UUID, Tenant] = {}

    async def add(self, t: Tenant) -> None:
        self._by_slug[t.slug] = t
        self._by_id[t.id] = t

    async def get_by_id(self, tid: UUID) -> Tenant | None:
        return self._by_id.get(tid)

    async def get_by_slug(self, slug: str) -> Tenant | None:
        return self._by_slug.get(slug)

    async def add_modulo(self, modulo) -> None:  # noqa: ANN001
        pass


class FakeUsuarioRepo:
    def __init__(self) -> None:
        self._by_email: dict[str, Usuario] = {}
        self._by_id: dict[UUID, Usuario] = {}

    async def add(self, u: Usuario) -> None:
        self._by_email[u.email] = u
        self._by_id[u.id] = u

    async def get_by_id(self, uid: UUID) -> Usuario | None:
        return self._by_id.get(uid)

    async def get_by_email(self, email: str) -> Usuario | None:
        return self._by_email.get(email)

    async def update(self, u: Usuario) -> None:
        self._by_email[u.email] = u
        self._by_id[u.id] = u


class FakeRolRepo:
    def __init__(self) -> None:
        self._by_id: dict[UUID, Rol] = {}
        self._asignaciones: list[tuple[UUID, UUID]] = []

    async def add(self, r: Rol) -> None:
        self._by_id[r.id] = r

    async def get_by_nombre(self, nombre: str) -> Rol | None:
        return next((r for r in self._by_id.values() if r.nombre == nombre), None)

    async def asignar_a_usuario(self, ur: UsuarioRol) -> None:
        self._asignaciones.append((ur.usuario_id, ur.rol_id))

    async def nombres_de_roles_de_usuario(self, usuario_id: UUID) -> list[str]:
        return [
            self._by_id[rid].nombre
            for (uid, rid) in self._asignaciones
            if uid == usuario_id and rid in self._by_id
        ]


class FakeSesionRepo:
    def __init__(self) -> None:
        self.sesiones: list = []

    async def add(self, s) -> None:  # noqa: ANN001
        self.sesiones.append(s)

    async def get_by_refresh_hash(self, h: str):  # noqa: ANN201
        return next((s for s in self.sesiones if s.refresh_token_hash == h), None)

    async def update(self, s) -> None:  # noqa: ANN001
        pass


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.tenants = FakeTenantRepo()
        self.usuarios = FakeUsuarioRepo()
        self.roles = FakeRolRepo()
        self.sesiones = FakeSesionRepo()
        self.committed = False

    async def __aenter__(self) -> "FakeUnitOfWork":
        return self

    async def __aexit__(self, *args) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        pass

    async def set_tenant(self, tenant_id) -> None:  # noqa: ANN001
        pass


class FakeHasher:
    def hash(self, plain: str) -> str:
        return f"hashed::{plain}"

    def verify(self, plain: str, hashed: str) -> bool:
        return hashed == f"hashed::{plain}"


class FakeTokenService:
    def create_access_token(self, *, subject, tenant_id, roles) -> str:  # noqa: ANN001
        return f"access::{subject}::{','.join(roles)}"

    def decode_access_token(self, token: str):  # noqa: ANN201
        raise NotImplementedError

    def generate_refresh_token(self) -> str:
        return "refresh-plano"

    def hash_refresh_token(self, refresh_token: str) -> str:
        return f"h::{refresh_token}"


async def _seed(uow: FakeUnitOfWork, hasher: FakeHasher) -> tuple[Tenant, Usuario]:
    tenant = Tenant(nombre="Test", slug="test-slug", estado="activo")
    await uow.tenants.add(tenant)
    usuario = Usuario(
        tenant_id=tenant.id,
        email="user@test.com",
        password_hash=hasher.hash("password123"),
        nombre="User",
    )
    await uow.usuarios.add(usuario)
    rol = Rol(tenant_id=tenant.id, nombre="admin")
    await uow.roles.add(rol)
    await uow.roles.asignar_a_usuario(
        UsuarioRol(tenant_id=tenant.id, usuario_id=usuario.id, rol_id=rol.id)
    )
    return tenant, usuario


async def test_login_exitoso_devuelve_tokens_y_commitea() -> None:
    uow = FakeUnitOfWork()
    hasher = FakeHasher()
    await _seed(uow, hasher)

    use_case = LoginUseCase(uow, hasher, FakeTokenService(), refresh_token_expire_days=7)
    result = await use_case.execute(
        tenant_slug="test-slug", email="user@test.com", password="password123"
    )

    assert result.access_token.startswith("access::")
    assert "admin" in result.access_token
    assert result.refresh_token == "refresh-plano"
    assert uow.committed is True
    assert len(uow.sesiones.sesiones) == 1


async def test_login_password_incorrecta_lanza_auth_error() -> None:
    uow = FakeUnitOfWork()
    hasher = FakeHasher()
    await _seed(uow, hasher)

    use_case = LoginUseCase(uow, hasher, FakeTokenService(), refresh_token_expire_days=7)
    with pytest.raises(AuthenticationError):
        await use_case.execute(
            tenant_slug="test-slug", email="user@test.com", password="incorrecta"
        )


async def test_login_tenant_inexistente_lanza_auth_error() -> None:
    uow = FakeUnitOfWork()
    hasher = FakeHasher()
    await _seed(uow, hasher)

    use_case = LoginUseCase(uow, hasher, FakeTokenService(), refresh_token_expire_days=7)
    with pytest.raises(AuthenticationError):
        await use_case.execute(
            tenant_slug="otro-tenant", email="user@test.com", password="password123"
        )
