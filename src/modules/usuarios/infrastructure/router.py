"""Router FastAPI del módulo usuarios / auth (capa infrastructure).

Endpoints delgados: validan entrada, invocan el use case y serializan la salida.
La lógica de negocio vive en application/domain.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from src.modules.usuarios.infrastructure.schemas import (
    AsignarRolesRequest,
    CambiarPasswordRequest,
    CrearUsuarioRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
    ResetPasswordRequest,
    TokenResponse,
    UsuarioResponse,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_asignar_roles_use_case,
    get_cambiar_password_use_case,
    get_current_principal,
    get_listar_usuarios_use_case,
    get_login_use_case,
    get_logout_use_case,
    get_refresh_use_case,
    get_registrar_usuario_use_case,
    get_reset_password_use_case,
    get_solicitar_reset_use_case,
    require_admin,
)
from src.shared.infrastructure.api.rate_limit import AUTH_RATE_LIMIT, limiter

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse, tags=["auth"])
@limiter.limit(AUTH_RATE_LIMIT)
async def login(
    payload: LoginRequest,
    request: Request,
    use_case=Depends(get_login_use_case),
) -> TokenResponse:
    result = await use_case.execute(
        tenant_slug=payload.tenant_slug,
        email=payload.email,
        password=payload.password,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return TokenResponse(
        access_token=result.access_token,
        refresh_token=result.refresh_token,
        must_change_password=result.must_change_password,
    )


@router.post("/auth/refresh", response_model=TokenResponse, tags=["auth"])
async def refresh(
    payload: RefreshRequest,
    use_case=Depends(get_refresh_use_case),
) -> TokenResponse:
    pair = await use_case.execute(
        tenant_slug=payload.tenant_slug, refresh_token=payload.refresh_token
    )
    return TokenResponse(access_token=pair.access_token, refresh_token=pair.refresh_token)


@router.post(
    "/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"]
)
async def logout(
    principal: Principal = Depends(get_current_principal),
    use_case=Depends(get_logout_use_case),
) -> None:
    await use_case.execute(
        tenant_id=principal.tenant_id, usuario_id=principal.usuario_id
    )


@router.get("/auth/me", response_model=MeResponse, tags=["auth"])
async def me(principal: Principal = Depends(get_current_principal)) -> MeResponse:
    return MeResponse(
        usuario_id=principal.usuario_id,
        tenant_id=principal.tenant_id,
        roles=list(principal.roles),
    )


@router.post(
    "/auth/cambiar-password",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["auth"],
)
async def cambiar_password(
    payload: CambiarPasswordRequest,
    principal: Principal = Depends(get_current_principal),
    use_case=Depends(get_cambiar_password_use_case),
) -> None:
    await use_case.execute(
        tenant_id=principal.tenant_id,
        usuario_id=principal.usuario_id,
        password_actual=payload.password_actual,
        password_nuevo=payload.password_nuevo,
    )


@router.post(
    "/auth/forgot-password",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["auth"],
    summary="Solicita el email de recuperación de contraseña (staff)",
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    use_case=Depends(get_solicitar_reset_use_case),
) -> None:
    # Responde 204 siempre (no revela si el email existe).
    await use_case.execute(tenant_slug=payload.tenant_slug, email=payload.email)


@router.post(
    "/auth/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["auth"],
    summary="Restablece la contraseña con el token recibido por email",
)
async def reset_password(
    payload: ResetPasswordRequest,
    use_case=Depends(get_reset_password_use_case),
) -> None:
    await use_case.execute(
        tenant_slug=payload.tenant_slug,
        token=payload.token,
        password_nuevo=payload.password_nuevo,
    )


@router.get("/usuarios", response_model=list[UsuarioResponse], tags=["usuarios"])
async def listar_usuarios(
    principal: Principal = Depends(require_admin),
    use_case=Depends(get_listar_usuarios_use_case),
) -> list[UsuarioResponse]:
    usuarios = await use_case.execute(tenant_id=principal.tenant_id)
    return [
        UsuarioResponse(
            id=u.id, email=u.email, nombre=u.nombre, apellido=u.apellido,
            activo=u.activo, must_change_password=u.must_change_password,
            roles=list(u.roles),
        )
        for u in usuarios
    ]


@router.post(
    "/usuarios",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["usuarios"],
)
async def crear_usuario(
    payload: CrearUsuarioRequest,
    principal: Principal = Depends(require_admin),
    use_case=Depends(get_registrar_usuario_use_case),
) -> UsuarioResponse:
    dto = await use_case.execute(
        tenant_id=principal.tenant_id,
        email=payload.email,
        password=payload.password,
        nombre=payload.nombre,
        apellido=payload.apellido,
        rol_nombre=payload.rol_nombre,
        creado_por=principal.usuario_id,
    )
    return UsuarioResponse(
        id=dto.id,
        email=dto.email,
        nombre=dto.nombre,
        apellido=dto.apellido,
        activo=dto.activo,
        must_change_password=dto.must_change_password,
        roles=list(dto.roles),
    )


@router.put(
    "/usuarios/{usuario_id}/roles",
    response_model=UsuarioResponse,
    tags=["usuarios"],
)
async def asignar_roles(
    usuario_id: UUID,
    payload: AsignarRolesRequest,
    principal: Principal = Depends(require_admin),
    use_case=Depends(get_asignar_roles_use_case),
) -> UsuarioResponse:
    dto = await use_case.execute(
        tenant_id=principal.tenant_id, usuario_id=usuario_id, roles=payload.roles
    )
    return UsuarioResponse(
        id=dto.id,
        email=dto.email,
        nombre=dto.nombre,
        apellido=dto.apellido,
        activo=dto.activo,
        must_change_password=dto.must_change_password,
        roles=list(dto.roles),
    )
