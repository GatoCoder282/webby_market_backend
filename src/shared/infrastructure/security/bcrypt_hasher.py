"""Adapter de hashing con bcrypt vía passlib (capa infrastructure).

Implementa el port PasswordHasher. bcrypt trunca a 72 bytes; passlib lo maneja.
"""

from __future__ import annotations

from passlib.context import CryptContext

from src.shared.application.ports.password_hasher import PasswordHasher


class BcryptPasswordHasher(PasswordHasher):
    def __init__(self) -> None:
        self._ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    def hash(self, plain_password: str) -> str:
        return self._ctx.hash(plain_password)

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        return self._ctx.verify(plain_password, hashed_password)
