"""Protocol de Unit of Work para los use cases de auth (capa application).

Declara los repositorios que necesita el sub-dominio de acceso. Incluye
`tenants` porque el login resuelve el tenant por slug. La implementación
concreta (infrastructure) lo satisface estructuralmente.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.tenants.domain.ports import TenantRepository
from src.modules.usuarios.domain.ports import (
    PasswordResetTokenRepository,
    RolRepository,
    SesionRepository,
    UsuarioRepository,
)


class AuthUnitOfWork(Protocol):
    tenants: TenantRepository
    usuarios: UsuarioRepository
    roles: RolRepository
    sesiones: SesionRepository
    password_reset_tokens: PasswordResetTokenRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "AuthUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
