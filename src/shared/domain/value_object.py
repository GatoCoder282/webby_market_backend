"""Base de Value Objects (capa domain, pura).

Un Value Object es inmutable y se compara por valor. Hereda de esta base como
dataclass frozen para obtener igualdad por valor, hash e inmutabilidad.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ValueObject:
    """Marcador base para Value Objects inmutables."""
