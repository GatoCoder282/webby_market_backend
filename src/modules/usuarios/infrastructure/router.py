"""Router FastAPI del módulo usuarios / auth (capa infrastructure).

Endpoints delgados: validan entrada, invocan el use case y serializan la salida.
La lógica de negocio vive en application/domain.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status

from src.modules.usuarios.infrastructure.schemas import (
    CambiarPasswordRequest,
    CrearUsuarioRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
    TokenResponse,
    UsuarioResponse,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_cambiar_password_use_case,
    get_current_principal,
    get_listar_usuarios_use_case,
    get_login_use_case,
    get_logout_use_case,
    get_refresh_use_case,
    get_registrar_usuario_use_case,
    require_admin,
)

router = APIRouter()


@router.post("/auth/login", response_model=TokenResponse, tags=["auth"])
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
