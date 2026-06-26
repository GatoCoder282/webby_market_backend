"""Port: emisión/validación de tokens (capa application).

Diseño de auth (ver spec):
- access token = JWT stateless de corta duración (~15 min), con claims de tenant y roles.
- refresh token = string opaco aleatorio (~7 días), almacenado HASHEADO en `sesiones`
  (revocable). No se usa JWT para refresh para poder invalidarlo en DB y evitar el
  límite de 72 bytes de bcrypt.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class AccessTokenClaims:
    subject: UUID  # usuario_id
    tenant_id: UUID
    roles: tuple[str, ...] = field(default_factory=tuple)


class TokenService(ABC):
    @abstractmethod
    def create_access_token(
        self, *, subject: UUID, tenant_id: UUID, roles: tuple[str, ...]
    ) -> str: ...

    @abstractmethod
    def decode_access_token(self, token: str) -> AccessTokenClaims:
        """Devuelve los claims o lanza AuthenticationError si es inválido/expirado."""

    @abstractmethod
    def generate_refresh_token(self) -> str:
        """Genera un refresh token opaco (alta entropía)."""

    @abstractmethod
    def hash_refresh_token(self, refresh_token: str) -> str:
        """Hash determinístico (sha256) para almacenar/comparar en `sesiones`."""

    # ─── Cliente web (e-commerce): cuenta GLOBAL, sin tenant en el token ───
    @abstractmethod
    def create_cliente_web_access(self, *, cuenta_id: UUID) -> str:
        """Access JWT de un cliente web (sub=cuenta_id, rol=cliente_web, sin tenant)."""

    @abstractmethod
    def create_cliente_web_refresh(self, *, cuenta_id: UUID) -> str:
        """Refresh JWT stateless del cliente web (más largo; no revocable en MVP)."""

    @abstractmethod
    def decode_cliente_web_access(self, token: str) -> UUID:
        """Devuelve el cuenta_id o lanza AuthenticationError."""

    @abstractmethod
    def decode_cliente_web_refresh(self, token: str) -> UUID:
        """Devuelve el cuenta_id o lanza AuthenticationError."""
