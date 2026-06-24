"""Router FastAPI del módulo inventario (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from src.modules.inventario.infrastructure.schemas import (
    AjusteStockRequest,
    EntradaStockRequest,
    InventarioResponse,
    MovimientoResponse,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_ajustar_stock_use_case,
    get_listar_movimientos_use_case,
    get_obtener_stock_use_case,
    get_registrar_entrada_use_case,
    get_stock_bajo_use_case,
    require_staff,
)

router = APIRouter(prefix="/inventario", tags=["inventario"])


@router.get("/productos/{producto_id}", response_model=list[InventarioResponse])
async def obtener_stock(
    producto_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_obtener_stock_use_case),
) -> list[InventarioResponse]:
    items = await uc.execute(tenant_id=principal.tenant_id, producto_id=producto_id)
    return [InventarioResponse(**i.__dict__) for i in items]


@router.post("/productos/{producto_id}/ajuste", response_model=InventarioResponse)
async def ajustar_stock(
    producto_id: UUID,
    payload: AjusteStockRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_ajustar_stock_use_case),
) -> InventarioResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, producto_id=producto_id,
        cantidad=payload.cantidad, motivo=payload.motivo,
        variante_id=payload.variante_id, usuario_id=principal.usuario_id,
    )
    return InventarioResponse(**dto.__dict__)


@router.post("/productos/{producto_id}/entrada", response_model=InventarioResponse)
async def registrar_entrada(
    producto_id: UUID,
    payload: EntradaStockRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_registrar_entrada_use_case),
) -> InventarioResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, producto_id=producto_id,
        cantidad=payload.cantidad, motivo=payload.motivo,
        variante_id=payload.variante_id, usuario_id=principal.usuario_id,
    )
    return InventarioResponse(**dto.__dict__)


@router.get(
    "/productos/{producto_id}/movimientos", response_model=list[MovimientoResponse]
)
async def listar_movimientos(
    producto_id: UUID,
    tipo: str | None = None,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_listar_movimientos_use_case),
) -> list[MovimientoResponse]:
    movs = await uc.execute(
        tenant_id=principal.tenant_id, producto_id=producto_id, tipo=tipo
    )
    return [MovimientoResponse(**m.__dict__) for m in movs]


@router.get("/alertas", response_model=list[InventarioResponse])
async def alertas_stock_bajo(
    principal: Principal = Depends(require_staff),
    uc=Depends(get_stock_bajo_use_case),
) -> list[InventarioResponse]:
    items = await uc.execute(tenant_id=principal.tenant_id)
    return [InventarioResponse(**i.__dict__) for i in items]
