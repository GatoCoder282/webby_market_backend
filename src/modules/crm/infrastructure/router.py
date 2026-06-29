"""Router FastAPI del módulo CRM (capa infrastructure) — completo (Parte 2)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status

from src.modules.crm.infrastructure.schemas import (
    AsignarListaRequest,
    AsignarSegmentoRequest,
    ClienteDetalleResponse,
    ClienteResponse,
    ContactoRequest,
    ContactoResponse,
    CrearClienteRequest,
    DireccionRequest,
    DireccionResponse,
    EditarClienteRequest,
    EditarDireccionRequest,
    ImportResultResponse,
    SegmentoRequest,
    SegmentoResponse,
)
from src.modules.pedidos.infrastructure.schemas import PedidoResponse
from src.shared.infrastructure.api.deps import (
    Principal,
    get_asignar_lista_use_case,
    get_contacto_use_cases,
    get_crear_cliente_use_case,
    get_desactivar_cliente_use_case,
    get_direccion_use_cases,
    get_editar_cliente_use_case,
    get_importar_excel_use_case,
    get_listar_clientes_use_case,
    get_listar_pedidos_use_case,
    get_obtener_cliente_use_case,
    get_segmento_use_cases,
    require_admin,
    require_staff,
)

router = APIRouter(prefix="/crm", tags=["crm"])


# ─── Clientes ───
@router.get("/clientes", response_model=list[ClienteResponse])
async def listar_clientes(
    tipo: str | None = None,
    q: str | None = None,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_listar_clientes_use_case),
) -> list[ClienteResponse]:
    clientes = await uc.execute(tenant_id=principal.tenant_id, tipo=tipo, busqueda=q)
    return [ClienteResponse(**c.__dict__) for c in clientes]


@router.post(
    "/clientes", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED
)
async def crear_cliente(
    payload: CrearClienteRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_crear_cliente_use_case),
) -> ClienteResponse:
    dto = await uc.execute(tenant_id=principal.tenant_id, **payload.model_dump())
    return ClienteResponse(**dto.__dict__)


@router.post(
    "/clientes/importar-excel",
    response_model=ImportResultResponse,
    status_code=status.HTTP_200_OK,
)
async def importar_clientes_excel(
    archivo: UploadFile = File(...),
    principal: Principal = Depends(require_admin),
    uc=Depends(get_importar_excel_use_case),
) -> ImportResultResponse:
    contenido = await archivo.read()
    dto = await uc.execute(tenant_id=principal.tenant_id, contenido=contenido)
    return ImportResultResponse(
        creados=dto.creados, actualizados=dto.actualizados, fallidos=dto.fallidos
    )


@router.get("/clientes/{cliente_id}", response_model=ClienteDetalleResponse)
async def obtener_cliente(
    cliente_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_obtener_cliente_use_case),
) -> ClienteDetalleResponse:
    dto = await uc.execute(tenant_id=principal.tenant_id, cliente_id=cliente_id)
    return ClienteDetalleResponse(**dto.__dict__)


@router.put("/clientes/{cliente_id}", response_model=ClienteResponse)
async def editar_cliente(
    cliente_id: UUID,
    payload: EditarClienteRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_editar_cliente_use_case),
) -> ClienteResponse:
    dto = await uc.execute(
        tenant_id=principal.tenant_id, cliente_id=cliente_id, **payload.model_dump()
    )
    return ClienteResponse(**dto.__dict__)


@router.patch("/clientes/{cliente_id}/toggle", response_model=ClienteResponse)
async def desactivar_cliente(
    cliente_id: UUID,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_desactivar_cliente_use_case),
) -> ClienteResponse:
    dto = await uc.execute(tenant_id=principal.tenant_id, cliente_id=cliente_id)
    return ClienteResponse(**dto.__dict__)


@router.get("/clientes/{cliente_id}/pedidos", response_model=list[PedidoResponse])
async def historial_pedidos(
    cliente_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_listar_pedidos_use_case),
) -> list[PedidoResponse]:
    pedidos = await uc.execute(tenant_id=principal.tenant_id, cliente_id=cliente_id)
    return [PedidoResponse(**p.__dict__) for p in pedidos]


@router.post(
    "/clientes/{cliente_id}/lista-precios",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Activación MANUAL del precio profesional (u otra lista) para un cliente",
    description=(
        "Asigna una lista de precios a un cliente. Es el **paso de activación "
        "manual** del precio profesional: declarar `cliente.tipo='profesional'` "
        "NO activa precios por sí solo; recién cuando el admin revisa los datos "
        "profesionales y asigna aquí la lista (la marcada con "
        "`tipo_cliente='profesional'`), el cliente recibe esos precios. Solo admin."
    ),
)
async def asignar_lista_precios(
    cliente_id: UUID,
    payload: AsignarListaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_asignar_lista_use_case),
) -> None:
    await uc.execute(
        tenant_id=principal.tenant_id, cliente_id=cliente_id, lista_id=payload.lista_id
    )


# ─── Direcciones ───
@router.post(
    "/clientes/{cliente_id}/direcciones",
    response_model=DireccionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def agregar_direccion(
    cliente_id: UUID,
    payload: DireccionRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_direccion_use_cases),
) -> DireccionResponse:
    dto = await uc.agregar(
        tenant_id=principal.tenant_id, cliente_id=cliente_id, **payload.model_dump()
    )
    return DireccionResponse(**dto.__dict__)


@router.put(
    "/clientes/{cliente_id}/direcciones/{direccion_id}",
    response_model=DireccionResponse,
)
async def editar_direccion(
    cliente_id: UUID,
    direccion_id: UUID,
    payload: EditarDireccionRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_direccion_use_cases),
) -> DireccionResponse:
    dto = await uc.editar(
        tenant_id=principal.tenant_id, direccion_id=direccion_id, **payload.model_dump()
    )
    return DireccionResponse(**dto.__dict__)


@router.delete(
    "/clientes/{cliente_id}/direcciones/{direccion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_direccion(
    cliente_id: UUID,
    direccion_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_direccion_use_cases),
) -> None:
    await uc.eliminar(tenant_id=principal.tenant_id, direccion_id=direccion_id)


# ─── Contactos ───
@router.post(
    "/clientes/{cliente_id}/contactos",
    response_model=ContactoResponse,
    status_code=status.HTTP_201_CREATED,
)
async def agregar_contacto(
    cliente_id: UUID,
    payload: ContactoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_contacto_use_cases),
) -> ContactoResponse:
    dto = await uc.agregar(
        tenant_id=principal.tenant_id, cliente_id=cliente_id, **payload.model_dump()
    )
    return ContactoResponse(**dto.__dict__)


# ─── Segmentos ───
@router.get("/segmentos", response_model=list[SegmentoResponse])
async def listar_segmentos(
    principal: Principal = Depends(require_staff),
    uc=Depends(get_segmento_use_cases),
) -> list[SegmentoResponse]:
    segmentos = await uc.listar(tenant_id=principal.tenant_id)
    return [SegmentoResponse(**s.__dict__) for s in segmentos]


@router.post(
    "/segmentos", response_model=SegmentoResponse, status_code=status.HTTP_201_CREATED
)
async def crear_segmento(
    payload: SegmentoRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_segmento_use_cases),
) -> SegmentoResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return SegmentoResponse(**dto.__dict__)


@router.post("/segmentos/{segmento_id}/clientes", status_code=status.HTTP_204_NO_CONTENT)
async def asignar_cliente_a_segmento(
    segmento_id: UUID,
    payload: AsignarSegmentoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_segmento_use_cases),
) -> None:
    await uc.asignar_cliente(
        tenant_id=principal.tenant_id, segmento_id=segmento_id,
        cliente_id=payload.cliente_id,
    )
