"""Dependencies de FastAPI: wiring de adapters + use cases + RBAC (capa infrastructure).

Aquí se concentra la Inyección de Dependencias con `Depends()` (sin Singleton
clásico). Cada use case recibe un UoW fresco por request y los adapters concretos.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.config.database import AsyncSessionLocal
from src.config.settings import settings
from src.modules.catalogo.application.use_cases import (
    CategoriaUseCases,
    EtiquetaUseCases,
    MarcaUseCases,
    ProductoImagenUseCases,
    ProductoRelacionUseCases,
    ProductoUseCases,
    ProductoVarianteUseCases,
)
from src.modules.crm.application.use_cases import (
    AsignarListaDePreciosUseCase,
    ContactoUseCases,
    CrearClienteUseCase,
    DesactivarClienteUseCase,
    DireccionUseCases,
    EditarClienteUseCase,
    ImportarClientesDesdeExcelUseCase,
    ListarClientesUseCase,
    ObtenerClienteUseCase,
    SegmentoUseCases,
)
from src.modules.inventario.application.services import InventarioService
from src.modules.inventario.application.use_cases import (
    AjustarStockUseCase,
    ListarMovimientosUseCase,
    ObtenerStockUseCase,
    ProductosConStockBajoUseCase,
    RegistrarEntradaUseCase,
)
from src.modules.pedidos.application.use_cases import (
    CambiarEstadoPedidoUseCase,
    CancelarPedidoUseCase,
    ConfirmarVentaUseCase,
    CrearPedidoUseCase,
    GenerarMensajeWhatsAppUseCase,
    ListarPedidosUseCase,
    ObtenerPedidoUseCase,
    RegistrarVentaPresencialUseCase,
    ReOrdenarUseCase,
)
from src.modules.precios.application.use_cases import (
    ListaDePreciosUseCases,
    ObtenerPrecioParaClienteUseCase,
    PrecioUseCases,
)
from src.modules.precios.infrastructure.strategies import PrecioResolverSQL
from src.modules.tenants.application.use_cases import ObtenerTenantUseCase
from src.modules.usuarios.application.use_cases import (
    CambiarPasswordUseCase,
    ListarUsuariosUseCase,
    LoginUseCase,
    LogoutUseCase,
    RefreshTokenUseCase,
    RegistrarUsuarioUseCase,
)
from src.shared.application.ports.password_hasher import PasswordHasher
from src.shared.application.ports.token_service import TokenService
from src.shared.domain.exceptions import AuthenticationError
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher
from src.shared.infrastructure.security.jwt_service import JWTTokenService

# ─── Adapters stateless (reutilizables entre requests) ───
_password_hasher = BcryptPasswordHasher()
_token_service = JWTTokenService(
    secret_key=settings.jwt_secret_key,
    algorithm=settings.jwt_algorithm,
    access_token_expire_minutes=settings.access_token_expire_minutes,
)


def get_password_hasher() -> PasswordHasher:
    return _password_hasher


def get_token_service() -> TokenService:
    return _token_service


def get_uow() -> SqlAlchemyUnitOfWork:
    """UoW nuevo por request (FastAPI cachea el resultado dentro del request)."""
    return SqlAlchemyUnitOfWork(AsyncSessionLocal)


# ─── Providers de use cases ───
def get_login_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    hasher: PasswordHasher = Depends(get_password_hasher),
    tokens: TokenService = Depends(get_token_service),
) -> LoginUseCase:
    return LoginUseCase(uow, hasher, tokens, settings.refresh_token_expire_days)


def get_refresh_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    tokens: TokenService = Depends(get_token_service),
) -> RefreshTokenUseCase:
    return RefreshTokenUseCase(uow, tokens, settings.refresh_token_expire_days)


def get_logout_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> LogoutUseCase:
    return LogoutUseCase(uow)


def get_registrar_usuario_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    hasher: PasswordHasher = Depends(get_password_hasher),
) -> RegistrarUsuarioUseCase:
    return RegistrarUsuarioUseCase(uow, hasher)


def get_listar_usuarios_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ListarUsuariosUseCase:
    return ListarUsuariosUseCase(uow)


def get_cambiar_password_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    hasher: PasswordHasher = Depends(get_password_hasher),
) -> CambiarPasswordUseCase:
    return CambiarPasswordUseCase(uow, hasher)


def get_obtener_tenant_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ObtenerTenantUseCase:
    return ObtenerTenantUseCase(uow)


def get_producto_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ProductoUseCases:
    return ProductoUseCases(uow)


def get_producto_imagen_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ProductoImagenUseCases:
    return ProductoImagenUseCases(uow)


def get_producto_variante_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ProductoVarianteUseCases:
    return ProductoVarianteUseCases(uow)


def get_producto_relacion_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ProductoRelacionUseCases:
    return ProductoRelacionUseCases(uow)


def get_categoria_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> CategoriaUseCases:
    return CategoriaUseCases(uow)


def get_marca_use_cases(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> MarcaUseCases:
    return MarcaUseCases(uow)


def get_etiqueta_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> EtiquetaUseCases:
    return EtiquetaUseCases(uow)


async def get_tenant_id_publico(
    x_tenant_slug: str = Header(..., alias="X-Tenant-Slug"),
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> UUID:
    """Resuelve el tenant para endpoints públicos (storefront) vía header
    X-Tenant-Slug. La tabla `tenants` no lleva RLS, por eso es seguro consultarla
    sin contexto de tenant."""
    async with uow:
        tenant = await uow.tenants.get_by_slug(x_tenant_slug)
    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tenant no encontrado."
        )
    return tenant.id


# ─── Autenticación y autorización (RBAC) ───
_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    """Identidad autenticada extraída del access token (JWT, stateless)."""

    usuario_id: UUID
    tenant_id: UUID
    roles: tuple[str, ...]


async def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    tokens: TokenService = Depends(get_token_service),
) -> Principal:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = tokens.decode_access_token(credentials.credentials)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    return Principal(
        usuario_id=claims.subject, tenant_id=claims.tenant_id, roles=claims.roles
    )


def require_roles(*roles_permitidos: str):
    """Genera una dependency que exige al menos uno de los roles. `admin` siempre pasa.

    Se usa como dependency (`Depends(require_admin)`), evitando lógica de permisos
    dispersa en cada endpoint (RNF-06).
    """

    async def _checker(
        principal: Principal = Depends(get_current_principal),
    ) -> Principal:
        if "admin" in principal.roles:
            return principal
        if not any(rol in principal.roles for rol in roles_permitidos):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para esta acción.",
            )
        return principal

    return _checker


require_staff = require_roles("admin", "vendedor")
require_admin = require_roles("admin")


# ─── Servicios stateless de Parte 2 ───
_inventario_service = InventarioService()


def get_inventario_service() -> InventarioService:
    return _inventario_service


def get_precio_resolver(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> PrecioResolverSQL:
    return PrecioResolverSQL(uow)


# ─── Precios ───
def get_lista_precios_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ListaDePreciosUseCases:
    return ListaDePreciosUseCases(uow)


def get_precio_use_cases(uow: SqlAlchemyUnitOfWork = Depends(get_uow)) -> PrecioUseCases:
    return PrecioUseCases(uow)


def get_obtener_precio_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    resolver: PrecioResolverSQL = Depends(get_precio_resolver),
) -> ObtenerPrecioParaClienteUseCase:
    return ObtenerPrecioParaClienteUseCase(uow, resolver)


# ─── Inventario ───
def get_ajustar_stock_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    service: InventarioService = Depends(get_inventario_service),
) -> AjustarStockUseCase:
    return AjustarStockUseCase(uow, service)


def get_registrar_entrada_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    service: InventarioService = Depends(get_inventario_service),
) -> RegistrarEntradaUseCase:
    return RegistrarEntradaUseCase(uow, service)


def get_obtener_stock_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ObtenerStockUseCase:
    return ObtenerStockUseCase(uow)


def get_listar_movimientos_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ListarMovimientosUseCase:
    return ListarMovimientosUseCase(uow)


def get_stock_bajo_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ProductosConStockBajoUseCase:
    return ProductosConStockBajoUseCase(uow)


# ─── CRM ───
def get_crear_cliente_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> CrearClienteUseCase:
    return CrearClienteUseCase(uow)


def get_obtener_cliente_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ObtenerClienteUseCase:
    return ObtenerClienteUseCase(uow)


def get_listar_clientes_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ListarClientesUseCase:
    return ListarClientesUseCase(uow)


def get_asignar_lista_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> AsignarListaDePreciosUseCase:
    return AsignarListaDePreciosUseCase(uow)


def get_editar_cliente_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> EditarClienteUseCase:
    return EditarClienteUseCase(uow)


def get_desactivar_cliente_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> DesactivarClienteUseCase:
    return DesactivarClienteUseCase(uow)


def get_direccion_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> DireccionUseCases:
    return DireccionUseCases(uow)


def get_contacto_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ContactoUseCases:
    return ContactoUseCases(uow)


def get_segmento_use_cases(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> SegmentoUseCases:
    return SegmentoUseCases(uow)


def get_importar_excel_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ImportarClientesDesdeExcelUseCase:
    return ImportarClientesDesdeExcelUseCase(uow)


# ─── Pedidos ───
def get_crear_pedido_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    resolver: PrecioResolverSQL = Depends(get_precio_resolver),
    service: InventarioService = Depends(get_inventario_service),
) -> CrearPedidoUseCase:
    return CrearPedidoUseCase(uow, resolver, service)


def get_confirmar_venta_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    service: InventarioService = Depends(get_inventario_service),
) -> ConfirmarVentaUseCase:
    return ConfirmarVentaUseCase(uow, service)


def get_cancelar_pedido_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    service: InventarioService = Depends(get_inventario_service),
) -> CancelarPedidoUseCase:
    return CancelarPedidoUseCase(uow, service)


def get_cambiar_estado_pedido_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> CambiarEstadoPedidoUseCase:
    return CambiarEstadoPedidoUseCase(uow)


def get_registrar_venta_presencial_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    resolver: PrecioResolverSQL = Depends(get_precio_resolver),
    service: InventarioService = Depends(get_inventario_service),
) -> RegistrarVentaPresencialUseCase:
    return RegistrarVentaPresencialUseCase(uow, resolver, service)


def get_obtener_pedido_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ObtenerPedidoUseCase:
    return ObtenerPedidoUseCase(uow)


def get_listar_pedidos_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> ListarPedidosUseCase:
    return ListarPedidosUseCase(uow)


def get_generar_whatsapp_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
) -> GenerarMensajeWhatsAppUseCase:
    return GenerarMensajeWhatsAppUseCase(uow)


def get_reordenar_use_case(
    uow: SqlAlchemyUnitOfWork = Depends(get_uow),
    resolver: PrecioResolverSQL = Depends(get_precio_resolver),
    service: InventarioService = Depends(get_inventario_service),
) -> ReOrdenarUseCase:
    return ReOrdenarUseCase(uow, resolver, service)
