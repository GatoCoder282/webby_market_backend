"""Repositorios SQLAlchemy del módulo usuarios (capa infrastructure).

Aislamiento por tenant: las políticas RLS de PostgreSQL filtran a nivel de motor;
además se aplica un filtro de aplicación por `tenant_id` (defensa en profundidad),
leyendo el tenant actual desde session.info (lo setea el UoW).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.usuarios.domain.entities import (
    PasswordResetToken,
    Rol,
    Sesion,
    Usuario,
    UsuarioRol,
)
from src.modules.usuarios.domain.ports import (
    PasswordResetTokenRepository,
    RolRepository,
    SesionRepository,
    UsuarioRepository,
)
from src.modules.usuarios.infrastructure.models import (
    PasswordResetTokenModel,
    RolModel,
    SesionModel,
    UsuarioModel,
    UsuarioRolModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _usuario_to_entity(m: UsuarioModel) -> Usuario:
    return Usuario(
        id=m.id,
        tenant_id=m.tenant_id,
        email=m.email,
        password_hash=m.password_hash,
        nombre=m.nombre,
        apellido=m.apellido,
        activo=m.activo,
        must_change_password=m.must_change_password,
        ultimo_login=m.ultimo_login,
        creado_por=m.creado_por,
        creado_en=m.creado_en,
    )


def _sesion_to_entity(m: SesionModel) -> Sesion:
    return Sesion(
        id=m.id,
        tenant_id=m.tenant_id,
        usuario_id=m.usuario_id,
        refresh_token_hash=m.refresh_token_hash,
        expira_en=m.expira_en,
        ip=m.ip,
        user_agent=m.user_agent,
        revocado=m.revocado,
        creado_en=m.creado_en,
    )


class UsuarioRepositorySQLAlchemy(SQLAlchemyRepository, UsuarioRepository):
    async def add(self, usuario: Usuario) -> None:
        self._session.add(
            UsuarioModel(
                id=usuario.id,
                tenant_id=usuario.tenant_id,
                email=usuario.email,
                password_hash=usuario.password_hash,
                nombre=usuario.nombre,
                apellido=usuario.apellido,
                activo=usuario.activo,
                must_change_password=usuario.must_change_password,
                ultimo_login=usuario.ultimo_login,
                creado_por=usuario.creado_por,
            )
        )
        await self._session.flush()

    async def get_by_id(self, usuario_id: UUID) -> Usuario | None:
        stmt = select(UsuarioModel).where(UsuarioModel.id == usuario_id)
        if self._tenant_id is not None:
            stmt = stmt.where(UsuarioModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _usuario_to_entity(m) if m is not None else None

    async def get_by_email(self, email: str) -> Usuario | None:
        stmt = select(UsuarioModel).where(UsuarioModel.email == email)
        if self._tenant_id is not None:
            stmt = stmt.where(UsuarioModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _usuario_to_entity(m) if m is not None else None

    async def update(self, usuario: Usuario) -> None:
        await self._session.merge(
            UsuarioModel(
                id=usuario.id,
                tenant_id=usuario.tenant_id,
                email=usuario.email,
                password_hash=usuario.password_hash,
                nombre=usuario.nombre,
                apellido=usuario.apellido,
                activo=usuario.activo,
                must_change_password=usuario.must_change_password,
                ultimo_login=usuario.ultimo_login,
                creado_por=usuario.creado_por,
                creado_en=usuario.creado_en,
            )
        )
        await self._session.flush()

    async def listar(self) -> list[Usuario]:
        stmt = select(UsuarioModel)
        if self._tenant_id is not None:
            stmt = stmt.where(UsuarioModel.tenant_id == self._tenant_id)
        stmt = stmt.order_by(UsuarioModel.creado_en.desc())
        return [
            _usuario_to_entity(m)
            for m in (await self._session.execute(stmt)).scalars()
        ]


class RolRepositorySQLAlchemy(SQLAlchemyRepository, RolRepository):
    async def add(self, rol: Rol) -> None:
        self._session.add(
            RolModel(
                id=rol.id,
                tenant_id=rol.tenant_id,
                nombre=rol.nombre,
                es_sistema=rol.es_sistema,
                permisos=rol.permisos,
            )
        )
        await self._session.flush()

    async def get_by_nombre(self, nombre: str) -> Rol | None:
        stmt = select(RolModel).where(RolModel.nombre == nombre)
        if self._tenant_id is not None:
            stmt = stmt.where(RolModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        if m is None:
            return None
        return Rol(
            id=m.id,
            tenant_id=m.tenant_id,
            nombre=m.nombre,
            es_sistema=m.es_sistema,
            permisos=m.permisos,
        )

    async def asignar_a_usuario(self, usuario_rol: UsuarioRol) -> None:
        self._session.add(
            UsuarioRolModel(
                id=usuario_rol.id,
                tenant_id=usuario_rol.tenant_id,
                usuario_id=usuario_rol.usuario_id,
                rol_id=usuario_rol.rol_id,
                sucursal_id=usuario_rol.sucursal_id,
            )
        )
        await self._session.flush()

    async def reemplazar_roles_de_usuario(
        self, usuario_id: UUID, rol_ids: list[UUID]
    ) -> None:
        stmt = delete(UsuarioRolModel).where(UsuarioRolModel.usuario_id == usuario_id)
        if self._tenant_id is not None:
            stmt = stmt.where(UsuarioRolModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt)
        for rol_id in rol_ids:
            self._session.add(UsuarioRolModel(
                tenant_id=self._tenant_id, usuario_id=usuario_id, rol_id=rol_id,
            ))
        await self._session.flush()

    async def nombres_de_roles_de_usuario(self, usuario_id: UUID) -> list[str]:
        stmt = (
            select(RolModel.nombre)
            .join(UsuarioRolModel, UsuarioRolModel.rol_id == RolModel.id)
            .where(UsuarioRolModel.usuario_id == usuario_id)
        )
        if self._tenant_id is not None:
            stmt = stmt.where(RolModel.tenant_id == self._tenant_id)
        res = await self._session.execute(stmt)
        return list(res.scalars().all())


class SesionRepositorySQLAlchemy(SQLAlchemyRepository, SesionRepository):
    async def add(self, sesion: Sesion) -> None:
        self._session.add(
            SesionModel(
                id=sesion.id,
                tenant_id=sesion.tenant_id,
                usuario_id=sesion.usuario_id,
                refresh_token_hash=sesion.refresh_token_hash,
                expira_en=sesion.expira_en,
                ip=sesion.ip,
                user_agent=sesion.user_agent,
                revocado=sesion.revocado,
            )
        )
        await self._session.flush()

    async def get_by_refresh_hash(self, refresh_token_hash: str) -> Sesion | None:
        stmt = select(SesionModel).where(
            SesionModel.refresh_token_hash == refresh_token_hash
        )
        if self._tenant_id is not None:
            stmt = stmt.where(SesionModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _sesion_to_entity(m) if m is not None else None

    async def update(self, sesion: Sesion) -> None:
        await self._session.merge(
            SesionModel(
                id=sesion.id,
                tenant_id=sesion.tenant_id,
                usuario_id=sesion.usuario_id,
                refresh_token_hash=sesion.refresh_token_hash,
                expira_en=sesion.expira_en,
                ip=sesion.ip,
                user_agent=sesion.user_agent,
                revocado=sesion.revocado,
                creado_en=sesion.creado_en,
            )
        )
        await self._session.flush()

    async def revocar_todas_de_usuario(self, usuario_id: UUID) -> None:
        stmt = update(SesionModel).where(
            SesionModel.usuario_id == usuario_id,
            SesionModel.revocado.is_(False),
        )
        if self._tenant_id is not None:
            stmt = stmt.where(SesionModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt.values(revocado=True))


class PasswordResetTokenRepositorySQLAlchemy(
    SQLAlchemyRepository, PasswordResetTokenRepository
):
    async def add(self, token: PasswordResetToken) -> None:
        self._session.add(
            PasswordResetTokenModel(
                id=token.id,
                tenant_id=token.tenant_id,
                usuario_id=token.usuario_id,
                token_hash=token.token_hash,
                expira_en=token.expira_en,
                usado=token.usado,
            )
        )
        await self._session.flush()

    async def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        stmt = select(PasswordResetTokenModel).where(
            PasswordResetTokenModel.token_hash == token_hash
        )
        if self._tenant_id is not None:
            stmt = stmt.where(PasswordResetTokenModel.tenant_id == self._tenant_id)
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        if m is None:
            return None
        return PasswordResetToken(
            id=m.id, tenant_id=m.tenant_id, usuario_id=m.usuario_id,
            token_hash=m.token_hash, expira_en=m.expira_en, usado=m.usado,
        )

    async def marcar_usado(self, token_id: UUID) -> None:
        stmt = update(PasswordResetTokenModel).where(
            PasswordResetTokenModel.id == token_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(PasswordResetTokenModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt.values(usado=True))
