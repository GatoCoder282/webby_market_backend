"""OAuth Google: lógica de login/registro tras el callback. Parte 3, Bloque C.

Simula lo que hace el callback (Google ya devolvió el userinfo) invocando el use
case directamente, sin el roundtrip real a Google.
"""

from __future__ import annotations

from src.modules.ecommerce.application.use_cases import CuentaWebUseCases
from src.shared.infrastructure.email.console_email import ConsoleEmailSender
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher
from src.shared.infrastructure.security.jwt_service import JWTTokenService
from tests.integration.conftest import requires_db

pytestmark = requires_db


def _uc(factory) -> CuentaWebUseCases:  # noqa: ANN001
    return CuentaWebUseCases(
        SqlAlchemyUnitOfWork(factory),
        BcryptPasswordHasher(),
        JWTTokenService("test-secret"),
        ConsoleEmailSender(),
        "http://frontend",
    )


async def test_google_crea_cuenta_verificada_y_luego_loguea(test_session_factory):  # noqa: ANN001
    uc = _uc(test_session_factory)

    # Primer login → crea la cuenta (verificada, proveedor google).
    tokens = await uc.login_o_registro_google(
        email="g@x.com", nombre="Google User", oauth_id="sub-123"
    )
    assert tokens.access_token and tokens.refresh_token

    # Segundo login → reutiliza la cuenta (no duplica).
    tokens2 = await uc.login_o_registro_google(email="g@x.com", nombre="Google User")
    assert tokens2.access_token

    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        cuenta = await uow.cuentas_web.get_by_email("g@x.com")
    assert cuenta is not None
    assert cuenta.verificado is True
    assert cuenta.proveedor_oauth == "google"
    assert cuenta.oauth_id == "sub-123"


async def test_token_cliente_web_decodifica_cuenta(test_session_factory):  # noqa: ANN001
    uc = _uc(test_session_factory)
    tokens = await uc.login_o_registro_google(email="dec@x.com")
    svc = JWTTokenService("test-secret")
    async with SqlAlchemyUnitOfWork(test_session_factory) as uow:
        cuenta = await uow.cuentas_web.get_by_email("dec@x.com")
    assert svc.decode_cliente_web_access(tokens.access_token) == cuenta.id
