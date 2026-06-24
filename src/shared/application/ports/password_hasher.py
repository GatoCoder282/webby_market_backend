"""Port: hashing de contraseñas (capa application).

Abstrae el algoritmo concreto (bcrypt vía passlib en infraestructura), de modo
que los use cases no dependan de la librería.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, plain_password: str) -> str: ...

    @abstractmethod
    def verify(self, plain_password: str, hashed_password: str) -> bool: ...
