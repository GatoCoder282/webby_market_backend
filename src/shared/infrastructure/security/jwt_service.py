"""Adapter de tokens con PyJWT (capa infrastructure).

Implementa el port TokenService:
- access token = JWT firmado (HS256) con claims sub/tenant_id/roles/type/exp.
- refresh token = string opaco aleatorio; se persiste su hash sha256 en `sesiones`.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt

from src.shared.application.ports.token_service import AccessTokenClaims, TokenService
from src.shared.domain.exceptions import AuthenticationError


class JWTTokenService(TokenService):
    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 15,
    ) -> None:
        self._secret = secret_key
        self._alg = algorithm
        self._access_minutes = access_token_expire_minutes

    def create_access_token(
        self, *, subject: UUID, tenant_id: UUID, roles: tuple[str, ...]
    ) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(subject),
            "tenant_id": str(tenant_id),
            "roles": list(roles),
            "type": "access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self._access_minutes)).timestamp()),
        }
        return jwt.encode(payload, self._secret, algorithm=self._alg)

    def decode_access_token(self, token: str) -> AccessTokenClaims:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._alg])
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Token inválido o expirado.") from exc

        if payload.get("type") != "access":
            raise AuthenticationError("Tipo de token inválido.")
        try:
            return AccessTokenClaims(
                subject=UUID(payload["sub"]),
                tenant_id=UUID(payload["tenant_id"]),
                roles=tuple(payload.get("roles", [])),
            )
        except (KeyError, ValueError) as exc:
            raise AuthenticationError("Token malformado.") from exc

    def generate_refresh_token(self) -> str:
        return secrets.token_urlsafe(48)

    def hash_refresh_token(self, refresh_token: str) -> str:
        return hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
