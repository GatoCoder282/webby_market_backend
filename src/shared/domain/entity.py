"""Base de Entidades del dominio (capa domain, pura).

Una Entidad tiene identidad propia (id UUID) y es mutable; su igualdad se define
por identidad, no por atributos. Sin dependencias externas.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field


@dataclass(eq=False, kw_only=True)
class Entity:
    id: uuid.UUID = field(default_factory=uuid.uuid4)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Entity):
            return NotImplemented
        return type(self) is type(other) and self.id == other.id

    def __hash__(self) -> int:
        return hash((type(self).__name__, self.id))
