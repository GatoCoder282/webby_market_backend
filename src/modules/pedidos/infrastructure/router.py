"""Router FastAPI del módulo pedidos (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from src.modules.pedidos.application.dtos import (
    ItemPedidoInput,
    PedidoDetalleDTO,
    PedidoDTO,
)
from src.modules.pedidos.infrastructure.schemas import (
    CambiarEstadoRequest,
    CancelarRequest,
    CrearPedidoRequest,
    ItemPedidoSchema,
    PedidoDetalleResponse,
    PedidoItemResponse,
    PedidoResponse,
    VentaPresencialRequest,
    WhatsAppResponse,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_cambiar_estado_pedido_use_case,
    get_cancelar_pedido_use_case,
    get_confirmar_venta_use_case,
    get_crear_pedido_use_case,
    get_generar_whatsapp_use_case,
    get_listar_pedidos_use_case,
    get_obtener_pedido_use_case,
    get_registrar_venta_presencial_use_case,
    get_reordenar_use_case,
    require_admin,
    require_staff,
)

router = APIRouter(prefix="/pedidos", tags=["pedidos"])


def _to_inputs(items: list[ItemPedidoSchema]) -> list[ItemPedidoInput]:
    return [
        ItemPedidoInput(
            producto_id=i.producto_id, cantidad=i.cantidad,
            variante_id=i.variante_id, descuento=i.descuento,
        )
        for i in items
    ]


def _resumen(dto: PedidoDTO) -> PedidoResponse:
    return PedidoResponse(**dto.__dict__)


def _detalle(d: PedidoDetalleDTO) -> PedidoDetalleResponse:
    return PedidoDetalleResponse(
        **d.pedido.__dict__,
        notas_cliente=d.notas_cliente,
        notas_internas=d.notas_internas,
        items=[PedidoItemResponse(**i.__dict__) for i in d.items],
    )


@router.get("", response_model=list[PedidoResponse])
async def listar_pedidos(
    canal: str | None = None,
    estado: str | None = None,
    cliente_id: UUID | None = None,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_listar_pedidos_use_case),
) -> list[PedidoResponse]:
    pedidos = await uc.execute(
        tenant_id=principal.tenant_id, canal=canal, estado=estado, cliente_id=cliente_id
    )
    return [_resumen(p) for p in pedidos]


@router.post("", response_model=PedidoDetalleResponse, status_code=status.HTTP_201_CREATED)
async def crear_pedido(
    payload: CrearPedidoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_crear_pedido_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, canal=payload.canal,
        items=_to_inputs(payload.items), cliente_id=payload.cliente_id,
        notas_cliente=payload.notas_cliente, usuario_vendedor_id=principal.usuario_id,
        descuento_total=payload.descuento_total,
    )
    return _detalle(dto)


@router.post(
    "/presencial",
    response_model=PedidoDetalleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def registrar_venta_presencial(
    payload: VentaPresencialRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_registrar_venta_presencial_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, items=_to_inputs(payload.items),
        cliente_id=payload.cliente_id, usuario_vendedor_id=principal.usuario_id,
        notas_cliente=payload.notas_cliente, descuento_total=payload.descuento_total,
    )
    return _detalle(dto)


@router.get("/{pedido_id}", response_model=PedidoDetalleResponse)
async def obtener_pedido(
    pedido_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_obtener_pedido_use_case),
) -> PedidoDetalleResponse:
    return _detalle(await uc.execute(tenant_id=principal.tenant_id, pedido_id=pedido_id))


@router.patch("/{pedido_id}/estado", response_model=PedidoDetalleResponse)
async def cambiar_estado(
    pedido_id: UUID,
    payload: CambiarEstadoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_cambiar_estado_pedido_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, pedido_id=pedido_id,
        nuevo_estado=payload.nuevo_estado, usuario_id=principal.usuario_id,
        notas=payload.notas,
    )
    return _detalle(dto)


@router.post("/{pedido_id}/confirmar", response_model=PedidoDetalleResponse)
async def confirmar_venta(
    pedido_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_confirmar_venta_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, pedido_id=pedido_id, usuario_id=principal.usuario_id
    )
    return _detalle(dto)


@router.post("/{pedido_id}/cancelar", response_model=PedidoDetalleResponse)
async def cancelar_pedido(
    pedido_id: UUID,
    payload: CancelarRequest,
    principal: Principal = Depends(require_admin),  # matriz de roles: cancelar = solo admin
    uc=Depends(get_cancelar_pedido_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, pedido_id=pedido_id,
        usuario_id=principal.usuario_id, motivo=payload.motivo,
    )
    return _detalle(dto)


@router.get("/{pedido_id}/whatsapp", response_model=WhatsAppResponse)
async def generar_whatsapp(
    pedido_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_generar_whatsapp_use_case),
) -> WhatsAppResponse:
    url = await uc.execute(tenant_id=principal.tenant_id, pedido_id=pedido_id)
    return WhatsAppResponse(url=url)


@router.post("/{pedido_id}/reordenar", response_model=PedidoDetalleResponse)
async def reordenar(
    pedido_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_reordenar_use_case),
) -> PedidoDetalleResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, pedido_id=pedido_id,
        usuario_vendedor_id=principal.usuario_id,
    )
    return _detalle(dto)
