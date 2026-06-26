"""Ports (repositorios) del módulo ecommerce (capa domain)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from src.modules.ecommerce.domain.entities import (
    Carrito,
    CuentaClienteWeb,
    TokenCuentaWeb,
)


class CuentaClienteWebRepository(ABC):
    """Tabla GLOBAL (sin tenant_id, sin RLS). El aislamiento se garantiza en los
    endpoints (sólo devuelven la cuenta autenticada)."""

    @abstractmethod
    async def add(self, cuenta: CuentaClienteWeb) -> None: ...

    @abstractmethod
    async def get_by_id(self, cuenta_id: UUID) -> CuentaClienteWeb | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> CuentaClienteWeb | None: ...

    @abstractmethod
    async def update(self, cuenta: CuentaClienteWeb) -> None: ...


class TokenCuentaWebRepository(ABC):
    @abstractmethod
    async def add(self, token: TokenCuentaWeb) -> None: ...

    @abstractmethod
    async def get_by_hash(self, token_hash: str) -> TokenCuentaWeb | None: ...

    @abstractmethod
    async def marcar_usado(self, token_id: UUID) -> None: ...


class CarritoRepository(ABC):
    """Tenant-scoped (RLS). El tenant lo fija el UoW."""

    @abstractmethod
    async def get_by_cuenta(self, cuenta_cliente_id: UUID) -> Carrito | None: ...

    @abstractmethod
    async def get_by_session(self, session_id: str) -> Carrito | None: ...

    @abstractmethod
    async def add(self, carrito: Carrito) -> None: ...

    @abstractmethod
    async def update(self, carrito: Carrito) -> None: ...

    @abstractmethod
    async def delete(self, carrito_id: UUID) -> None: ...
