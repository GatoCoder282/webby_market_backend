"""Use cases del sub-dominio de acceso (capa application).

Dependen solo de ports (AuthUnitOfWork, PasswordHasher, TokenService), nunca de
adapters concretos → Dependency Inversion. Cada use case define un límite
transaccional con `async with uow`.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from src.modules.usuarios.application.dtos import LoginResult, TokenPair, UsuarioDTO
from src.modules.usuarios.application.unit_of_work import AuthUnitOfWork
from src.modules.usuarios.domain.entities import Sesion, Usuario, UsuarioRol
from src.modules.usuarios.domain.value_objects import Email, Password
from src.shared.application.ports.password_hasher import PasswordHasher
from src.shared.application.ports.token_service import TokenService
from src.shared.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

_CREDENCIALES_INVALIDAS = "Email o contraseña incorrectos."


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


class ListarUsuariosUseCase:
    """Lista los usuarios (staff) del tenant con sus roles. Acción de admin."""

    def __init__(self, uow: AuthUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID) -> list[UsuarioDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            usuarios = await uow.usuarios.listar()
            resultado: list[UsuarioDTO] = []
            for u in usuarios:
                roles = tuple(await uow.roles.nombres_de_roles_de_usuario(u.id))
                resultado.append(UsuarioDTO(
                    id=u.id, email=u.email, nombre=u.nombre, apellido=u.apellido,
                    activo=u.activo, must_change_password=u.must_change_password,
                    roles=roles,
                ))
            return resultado


class RegistrarUsuarioUseCase:
    """Alta de un usuario de staff dentro del tenant actual (acción de admin)."""

    def __init__(self, uow: AuthUnitOfWork, hasher: PasswordHasher) -> None:
        self._uow = uow
        self._hasher = hasher

    async def execute(
        self,
        *,
        tenant_id: UUID,
        email: str,
        password: str,
        nombre: str,
        apellido: str | None = None,
        rol_nombre: str = "vendedor",
        creado_por: UUID | None = None,
        must_change_password: bool = True,
    ) -> UsuarioDTO:
        email_norm = Email(email).value
        Password(password)  # valida política; lanza ValidationError si no cumple

        async with self._uow as uow:
            await uow.set_tenant(tenant_id)

            if await uow.usuarios.get_by_email(email_norm) is not None:
                raise ConflictError("Ya existe un usuario con ese email en este tenant.")

            rol = await uow.roles.get_by_nombre(rol_nombre)
            if rol is None:
                raise NotFoundError(f"El rol '{rol_nombre}' no existe en este tenant.")

            usuario = Usuario(
                tenant_id=tenant_id,
                email=email_norm,
                password_hash=self._hasher.hash(password),
                nombre=nombre,
                apellido=apellido,
                must_change_password=must_change_password,
                creado_por=creado_por,
            )
            await uow.usuarios.add(usuario)
            await uow.roles.asignar_a_usuario(
                UsuarioRol(tenant_id=tenant_id, usuario_id=usuario.id, rol_id=rol.id)
            )
            await uow.commit()

            return UsuarioDTO(
                id=usuario.id,
                email=usuario.email,
                nombre=usuario.nombre,
                apellido=usuario.apellido,
                activo=usuario.activo,
                must_change_password=usuario.must_change_password,
                roles=(rol.nombre,),
            )


class LoginUseCase:
    def __init__(
        self,
        uow: AuthUnitOfWork,
        hasher: PasswordHasher,
        tokens: TokenService,
        refresh_token_expire_days: int,
    ) -> None:
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens
        self._refresh_days = refresh_token_expire_days

    async def execute(
        self,
        *,
        tenant_slug: str,
        email: str,
        password: str,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> LoginResult:
        async with self._uow as uow:
            tenant = await uow.tenants.get_by_slug(tenant_slug)
            if tenant is None or not tenant.esta_activo:
                raise AuthenticationError(_CREDENCIALES_INVALIDAS)

            await uow.set_tenant(tenant.id)

            try:
                email_norm = Email(email).value
            except ValidationError as exc:  # no revelar si el email es válido o no
                raise AuthenticationError(_CREDENCIALES_INVALIDAS) from exc

            usuario = await uow.usuarios.get_by_email(email_norm)
            if (
                usuario is None
                or not usuario.activo
                or not self._hasher.verify(password, usuario.password_hash)
            ):
                raise AuthenticationError(_CREDENCIALES_INVALIDAS)

            roles = tuple(await uow.roles.nombres_de_roles_de_usuario(usuario.id))
            now = _ahora()
            access = self._tokens.create_access_token(
                subject=usuario.id, tenant_id=tenant.id, roles=roles
            )
            refresh_plain = self._tokens.generate_refresh_token()
            await uow.sesiones.add(
                Sesion(
                    tenant_id=tenant.id,
                    usuario_id=usuario.id,
                    refresh_token_hash=self._tokens.hash_refresh_token(refresh_plain),
                    expira_en=now + timedelta(days=self._refresh_days),
                    ip=ip,
                    user_agent=user_agent,
                )
            )
            usuario.registrar_login(now)
            await uow.usuarios.update(usuario)
            await uow.commit()

            return LoginResult(
                access_token=access,
                refresh_token=refresh_plain,
                usuario_id=usuario.id,
                must_change_password=usuario.must_change_password,
            )


class RefreshTokenUseCase:
    """Rota el refresh token: revoca la sesión presentada y emite un par nuevo."""

    def __init__(
        self, uow: AuthUnitOfWork, tokens: TokenService, refresh_token_expire_days: int
    ) -> None:
        self._uow = uow
        self._tokens = tokens
        self._refresh_days = refresh_token_expire_days

    async def execute(self, *, tenant_slug: str, refresh_token: str) -> TokenPair:
        async with self._uow as uow:
            tenant = await uow.tenants.get_by_slug(tenant_slug)
            if tenant is None:
                raise AuthenticationError("Refresh token inválido o expirado.")
            await uow.set_tenant(tenant.id)

            now = _ahora()
            token_hash = self._tokens.hash_refresh_token(refresh_token)
            sesion = await uow.sesiones.get_by_refresh_hash(token_hash)
            if sesion is None or not sesion.esta_vigente(now):
                raise AuthenticationError("Refresh token inválido o expirado.")

            sesion.revocar()
            await uow.sesiones.update(sesion)

            roles = tuple(
                await uow.roles.nombres_de_roles_de_usuario(sesion.usuario_id)
            )
            access = self._tokens.create_access_token(
                subject=sesion.usuario_id, tenant_id=tenant.id, roles=roles
            )
            nuevo_refresh = self._tokens.generate_refresh_token()
            await uow.sesiones.add(
                Sesion(
                    tenant_id=tenant.id,
                    usuario_id=sesion.usuario_id,
                    refresh_token_hash=self._tokens.hash_refresh_token(nuevo_refresh),
                    expira_en=now + timedelta(days=self._refresh_days),
                    ip=sesion.ip,
                    user_agent=sesion.user_agent,
                )
            )
            await uow.commit()
            return TokenPair(access_token=access, refresh_token=nuevo_refresh)


class LogoutUseCase:
    """Cierra sesión revocando TODOS los refresh tokens activos del usuario.

    Importante (auth stateless): el access token (JWT) NO se invalida acá; sigue
    siendo válido hasta que expira (~15 min). El logout impide RENOVAR la sesión
    (revoca los refresh tokens). La invalidación inmediata del access token es
    responsabilidad del cliente: debe descartar el token que tiene guardado.
    """

    def __init__(self, uow: AuthUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, usuario_id: UUID) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            await uow.sesiones.revocar_todas_de_usuario(usuario_id)
            await uow.commit()


class CambiarPasswordUseCase:
    def __init__(self, uow: AuthUnitOfWork, hasher: PasswordHasher) -> None:
        self._uow = uow
        self._hasher = hasher

    async def execute(
        self,
        *,
        tenant_id: UUID,
        usuario_id: UUID,
        password_actual: str,
        password_nuevo: str,
    ) -> None:
        Password(password_nuevo)  # valida política

        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            usuario = await uow.usuarios.get_by_id(usuario_id)
            if usuario is None:
                raise NotFoundError("Usuario no encontrado.")
            if not self._hasher.verify(password_actual, usuario.password_hash):
                raise AuthenticationError("La contraseña actual es incorrecta.")
            if self._hasher.verify(password_nuevo, usuario.password_hash):
                raise ValidationError(
                    "La nueva contraseña debe ser distinta a la actual."
                )

            usuario.cambiar_password(self._hasher.hash(password_nuevo))
            await uow.usuarios.update(usuario)
            await uow.commit()
