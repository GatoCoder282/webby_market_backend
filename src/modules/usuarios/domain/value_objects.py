"""Value Objects del módulo usuarios (capa domain, pura)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from src.shared.domain.exceptions import ValidationError
from src.shared.domain.value_object import ValueObject

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MIN_PASSWORD_LEN = 8


@dataclass(frozen=True)
class Email(ValueObject):
    """Email validado y normalizado (trim + lowercase)."""

    value: str

    def __post_init__(self) -> None:
        normalized = self.value.strip().lower()
        if not _EMAIL_RE.match(normalized):
            raise ValidationError(f"Email inválido: {self.value!r}")
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Password(ValueObject):
    """Contraseña en texto plano con política mínima. Se usa al registrar/cambiar,
    antes de hashear; nunca se persiste."""

    value: str

    def __post_init__(self) -> None:
        if len(self.value) < _MIN_PASSWORD_LEN:
            raise ValidationError(
                f"La contraseña debe tener al menos {_MIN_PASSWORD_LEN} caracteres."
            )

    def __str__(self) -> str:  # evita exponer el valor en logs accidentalmente
        return "********"
