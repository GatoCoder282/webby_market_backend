"""Router FastAPI del módulo ecommerce / storefront (capa infrastructure).

Auth de cliente web (cuenta global) + perfil + carrito + checkout. El tenant de las
operaciones por tienda se resuelve por el header X-Tenant-Slug (get_tenant_id_publico).
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.config.settings import settings
from src.modules.ecommerce.infrastructure.oauth import oauth
from src.shared.infrastructure.api.rate_limit import AUTH_RATE_LIMIT, limiter
from src.modules.ecommerce.infrastructure.schemas import (
    ActualizarCantidadRequest,
    AgregarItemRequest,
    CarritoResponse,
    CheckoutResponse,
    CuentaWebResponse,
    EditarPerfilRequest,
    ForgotPasswordWebRequest,
    LoginWebRequest,
    PedidoResumenResponse,
    PerfilResponse,
    RefreshWebRequest,
    RegistroProfesionalRequest,
    RegistroPublicoRequest,
    ResetPasswordWebRequest,
    TokensResponse,
)
from src.shared.infrastructure.api.deps import (
    ClienteWebPrincipal,
    get_carrito_owner,
    get_carrito_use_cases,
    get_checkout_use_case,
    get_cuenta_web_use_cases,
    get_tenant_id_publico,
    require_cliente_web,
)

router = APIRouter(prefix="/ecommerce", tags=["ecommerce"])


def _carrito_response(dto) -> CarritoResponse:  # noqa: ANN001
    return CarritoResponse(
        id=dto.id,
        items=[i.__dict__ for i in dto.items],
    )


# ════════════ Auth de cliente web ════════════
@router.post("/auth/register/public", response_model=CuentaWebResponse, status_code=201)
async def registrar_publico(
    payload: RegistroPublicoRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> CuentaWebResponse:
    dto = await uc.registrar(
        email=payload.email, password=payload.password, nombre=payload.nombre,
        telefono=payload.telefono, tipo_declarado="publico",
    )
    return CuentaWebResponse(**dto.__dict__)


@router.post(
    "/auth/register/professional", response_model=CuentaWebResponse, status_code=201
)
async def registrar_profesional(
    payload: RegistroProfesionalRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> CuentaWebResponse:
    dto = await uc.registrar(
        email=payload.email, password=payload.password, nombre=payload.nombre,
        telefono=payload.telefono, tipo_declarado="profesional",
        datos_profesionales=payload.datos_profesionales,
    )
    return CuentaWebResponse(**dto.__dict__)


@router.post("/auth/login", response_model=TokensResponse)
@limiter.limit(AUTH_RATE_LIMIT)
async def login_web(
    request: Request,
    payload: LoginWebRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> TokensResponse:
    tokens, _ = await uc.login(email=payload.email, password=payload.password)
    return TokensResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.post("/auth/refresh", response_model=TokensResponse)
async def refresh_web(
    payload: RefreshWebRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> TokensResponse:
    tokens = await uc.refresh(refresh_token=payload.refresh_token)
    return TokensResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


def _oauth_503() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail={
            "code": "oauth_no_configurado",
            "message": "El login con Google no está configurado en este entorno.",
        },
    )


@router.get("/auth/google", summary="Inicia el login con Google (redirect a Google)")
async def google_login(request: Request, tenant_slug: str | None = None) -> object:
    if not settings.google_oauth_configurado:
        raise _oauth_503()
    if tenant_slug:
        request.session["tenant_slug"] = tenant_slug  # contexto para el callback
    return await oauth.google.authorize_redirect(request, settings.google_redirect_uri)


@router.get("/auth/google/callback", response_model=TokensResponse)
async def google_callback(
    request: Request,
    uc=Depends(get_cuenta_web_use_cases),
) -> TokensResponse:
    if not settings.google_oauth_configurado:
        raise _oauth_503()
    token = await oauth.google.authorize_access_token(request)
    userinfo = token.get("userinfo") or {}
    email = userinfo.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "oauth_error", "message": "Google no devolvió un email."},
        )
    # En producción se redirige al frontend con el token; acá se devuelve JSON.
    tokens = await uc.login_o_registro_google(
        email=email, nombre=userinfo.get("name"), oauth_id=userinfo.get("sub")
    )
    return TokensResponse(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.get("/auth/verify-email")
async def verify_email(
    token: str,
    uc=Depends(get_cuenta_web_use_cases),
) -> dict:
    await uc.verificar_email(token=token)
    return {"verificado": True}


@router.post("/auth/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
async def forgot_password_web(
    payload: ForgotPasswordWebRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> None:
    await uc.solicitar_reset(email=payload.email)


@router.post("/auth/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset_password_web(
    payload: ResetPasswordWebRequest,
    uc=Depends(get_cuenta_web_use_cases),
) -> None:
    await uc.reset_password(token=payload.token, password_nuevo=payload.password_nuevo)


# ════════════ Perfil (cuenta autenticada) ════════════
@router.get("/me", response_model=PerfilResponse)
async def mi_perfil(
    principal: ClienteWebPrincipal = Depends(require_cliente_web),
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_cuenta_web_use_cases),
) -> PerfilResponse:
    cuenta, pedidos = await uc.obtener_perfil(
        cuenta_id=principal.cuenta_id, tenant_id=tenant_id
    )
    return PerfilResponse(
        cuenta=CuentaWebResponse(**cuenta.__dict__),
        pedidos=[
            PedidoResumenResponse(
                id=p.id, numero_pedido=p.numero_pedido, estado=p.estado,
                total=p.total, moneda=p.moneda,
            )
            for p in pedidos
        ],
    )


@router.put("/me", response_model=CuentaWebResponse)
async def editar_mi_perfil(
    payload: EditarPerfilRequest,
    principal: ClienteWebPrincipal = Depends(require_cliente_web),
    uc=Depends(get_cuenta_web_use_cases),
) -> CuentaWebResponse:
    dto = await uc.editar_perfil(
        cuenta_id=principal.cuenta_id, nombre=payload.nombre, telefono=payload.telefono
    )
    return CuentaWebResponse(**dto.__dict__)


@router.get("/me/pedidos", response_model=list[PedidoResumenResponse])
async def mis_pedidos(
    principal: ClienteWebPrincipal = Depends(require_cliente_web),
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_cuenta_web_use_cases),
) -> list[PedidoResumenResponse]:
    _, pedidos = await uc.obtener_perfil(
        cuenta_id=principal.cuenta_id, tenant_id=tenant_id
    )
    return [
        PedidoResumenResponse(
            id=p.id, numero_pedido=p.numero_pedido, estado=p.estado,
            total=p.total, moneda=p.moneda,
        )
        for p in pedidos
    ]


# ════════════ Carrito (público o autenticado) ════════════
@router.get("/carrito", response_model=CarritoResponse)
async def obtener_carrito(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    owner: tuple = Depends(get_carrito_owner),
    uc=Depends(get_carrito_use_cases),
) -> CarritoResponse:
    cuenta_id, session_id = owner
    dto = await uc.obtener(tenant_id=tenant_id, cuenta_id=cuenta_id, session_id=session_id)
    return _carrito_response(dto)


@router.post("/carrito/items", response_model=CarritoResponse, status_code=201)
async def agregar_item(
    payload: AgregarItemRequest,
    tenant_id: UUID = Depends(get_tenant_id_publico),
    owner: tuple = Depends(get_carrito_owner),
    uc=Depends(get_carrito_use_cases),
) -> CarritoResponse:
    cuenta_id, session_id = owner
    dto = await uc.agregar_item(
        tenant_id=tenant_id, producto_id=payload.producto_id, cantidad=payload.cantidad,
        variante_id=payload.variante_id, cuenta_id=cuenta_id, session_id=session_id,
    )
    return _carrito_response(dto)


@router.put("/carrito/items/{producto_id}", response_model=CarritoResponse)
async def actualizar_item(
    producto_id: UUID,
    payload: ActualizarCantidadRequest,
    tenant_id: UUID = Depends(get_tenant_id_publico),
    owner: tuple = Depends(get_carrito_owner),
    uc=Depends(get_carrito_use_cases),
) -> CarritoResponse:
    cuenta_id, session_id = owner
    dto = await uc.actualizar_cantidad(
        tenant_id=tenant_id, producto_id=producto_id, cantidad=payload.cantidad,
        cuenta_id=cuenta_id, session_id=session_id,
    )
    return _carrito_response(dto)


@router.delete("/carrito/items/{producto_id}", response_model=CarritoResponse)
async def eliminar_item(
    producto_id: UUID,
    tenant_id: UUID = Depends(get_tenant_id_publico),
    owner: tuple = Depends(get_carrito_owner),
    uc=Depends(get_carrito_use_cases),
) -> CarritoResponse:
    cuenta_id, session_id = owner
    dto = await uc.eliminar_item(
        tenant_id=tenant_id, producto_id=producto_id,
        cuenta_id=cuenta_id, session_id=session_id,
    )
    return _carrito_response(dto)


@router.delete("/carrito", status_code=status.HTTP_204_NO_CONTENT)
async def vaciar_carrito(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    owner: tuple = Depends(get_carrito_owner),
    uc=Depends(get_carrito_use_cases),
) -> None:
    cuenta_id, session_id = owner
    await uc.vaciar(tenant_id=tenant_id, cuenta_id=cuenta_id, session_id=session_id)


@router.post("/carrito/checkout", response_model=CheckoutResponse)
async def checkout(
    principal: ClienteWebPrincipal = Depends(require_cliente_web),
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_checkout_use_case),
) -> CheckoutResponse:
    pedido, url = await uc.execute(tenant_id=tenant_id, cuenta_id=principal.cuenta_id)
    return CheckoutResponse(
        pedido_id=pedido.pedido.id,
        numero_pedido=pedido.pedido.numero_pedido,
        total=pedido.pedido.total,
        moneda=pedido.pedido.moneda,
        whatsapp_url=url,
    )
