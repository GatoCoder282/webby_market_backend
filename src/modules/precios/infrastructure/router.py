"""Router FastAPI del módulo precios (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from src.modules.precios.infrastructure.schemas import (
    CrearListaRequest,
    EditarListaRequest,
    ListaResponse,
    PrecioResponse,
    SetPrecioRequest,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_lista_precios_use_cases,
    get_precio_use_cases,
    require_admin,
    require_staff,
)

router = APIRouter(prefix="/precios", tags=["precios"])


@router.get("/listas", response_model=list[ListaResponse])
async def listar_listas(
    principal: Principal = Depends(require_staff),
    uc=Depends(get_lista_precios_use_cases),
) -> list[ListaResponse]:
    listas = await uc.listar(tenant_id=principal.tenant_id)
    return [ListaResponse(**lista.__dict__) for lista in listas]


@router.post(
    "/listas", response_model=ListaResponse, status_code=status.HTTP_201_CREATED
)
async def crear_lista(
    payload: CrearListaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_lista_precios_use_cases),
) -> ListaResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return ListaResponse(**dto.__dict__)


@router.put("/listas/{lista_id}", response_model=ListaResponse)
async def editar_lista(
    lista_id: UUID,
    payload: EditarListaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_lista_precios_use_cases),
) -> ListaResponse:
    dto = await uc.editar(
        tenant_id=principal.tenant_id, lista_id=lista_id, **payload.model_dump()
    )
    return ListaResponse(**dto.__dict__)


@router.post(
    "/productos/{producto_id}",
    response_model=PrecioResponse,
    status_code=status.HTTP_201_CREATED,
)
async def set_precio(
    producto_id: UUID,
    payload: SetPrecioRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_precio_use_cases),
) -> PrecioResponse:
    dto = await uc.set_precio(
        tenant_id=principal.tenant_id, producto_id=producto_id, **payload.model_dump()
    )
    return PrecioResponse(**dto.__dict__)


@router.get("/productos/{producto_id}", response_model=list[PrecioResponse])
async def listar_precios_producto(
    producto_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_precio_use_cases),
) -> list[PrecioResponse]:
    precios = await uc.listar_por_producto(
        tenant_id=principal.tenant_id, producto_id=producto_id
    )
    return [PrecioResponse(**p.__dict__) for p in precios]
