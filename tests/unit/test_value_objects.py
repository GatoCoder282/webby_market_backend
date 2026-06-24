"""Tests unitarios de Value Objects (capa domain, sin DB)."""

from __future__ import annotations

import pytest

from src.modules.usuarios.domain.value_objects import Email, Password
from src.shared.domain.exceptions import ValidationError


def test_email_normaliza_trim_y_lowercase() -> None:
    assert Email("  Admin@Mail.COM ").value == "admin@mail.com"


@pytest.mark.parametrize("invalido", ["", "sin-arroba", "a@b", "a b@c.com", "@x.com"])
def test_email_invalido_lanza_validation_error(invalido: str) -> None:
    with pytest.raises(ValidationError):
        Email(invalido)


def test_password_acepta_longitud_minima() -> None:
    assert Password("12345678").value == "12345678"


def test_password_corta_lanza_validation_error() -> None:
    with pytest.raises(ValidationError):
        Password("corta")


def test_password_no_expone_valor_en_str() -> None:
    assert str(Password("supersecreta")) == "********"
