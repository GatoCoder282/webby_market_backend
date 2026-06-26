"""Ports del módulo usuarios (capa domain).

Interfaces de repositorio para Usuario, Rol/UsuarioRol y Sesion. El aislamiento
por tenant lo aplican las implementaciones (RLS + filtro de aplicación), sin que
los use cases tengan que pasar tenant_id en cada llamada.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.modules.usuarios.domain.entities import (
    PasswordResetToken,
    Rol,
    Sesion,
    Usuario,
    UsuarioRol,
)


class UsuarioRepository(ABC):
    @abstractmethod
    async def add(self, usuario: Usuario) -> None: ...

    @abstractmethod
    async def get_by_id(self, usuario_id: UUID) -> Usuario | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> Usuario | None: ...

    @abstractmethod
    async def update(self, usuario: Usuario) -> None: ...

    @abstractmethod
    async def listar(self) -> list[Usuario]: ...


class RolRepository(ABC):
    @abstractmethod
    async def add(self, rol: Rol) -> None: ...

    @abstractmethod
    async def get_by_nombre(self, nombre: str) -> Rol | None: ...

    @abstractmethod
    async def asignar_a_usuario(self, usuario_rol: UsuarioRol) -> None: ...

    @abstractmethod
    async def reemplazar_roles_de_usuario(
        self, usuario_id: UUID, rol_ids: list[UUID]
    ) -> None:
        """Reemplaza por completo los roles del usuario (PUT /usuarios/{id}/roles)."""

    @abstractmethod
    async def nombres_de_roles_de_usuario(self, usuario_id: UUID) -> list[str]: ...


class SesionRepository(ABC):
    @abstractmethod
    async def add(self, sesion: Sesion) -> None: ...

    @abstractmethod
    async def get_by_refresh_hash(self, refresh_token_hash: str) -> Sesion | None: ...

    @abstractmethod
    async def update(self, sesion: Sesion) -> None: ...

    @abstractmethod
    async def revocar_todas_de_usuario(self, usuario_id: UUID) -> None:
        """Revoca todas las sesiones activas del usuario (logout)."""


class PasswordResetTokenRepository(ABC):
    @abstractmethod
    async def add(self, token: PasswordResetToken) -> None: ...

    @abstractmethod
    async def get_by_hash(self, token_hash: str) -> PasswordResetToken | None: ...

    @abstractmethod
    async def marcar_usado(self, token_id: UUID) -> None: ...
