"""Router FastAPI del módulo catálogo (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from src.modules.catalogo.application.dtos import ProductoDetalleDTO, ProductoDTO
from src.modules.catalogo.domain.ports import FiltrosProducto
from src.modules.catalogo.infrastructure.schemas import (
    AgregarRelacionRequest,
    AgregarVarianteRequest,
    CategoriaResponse,
    CrearCategoriaRequest,
    CrearEtiquetaRequest,
    CrearMarcaRequest,
    CrearProductoRequest,
    EditarProductoRequest,
    EditarVarianteRequest,
    EtiquetaResponse,
    ImagenResponse,
    MarcaResponse,
    ProductoDetalleResponse,
    ProductoResponse,
    ReordenarImagenesRequest,
    VarianteResponse,
)
from src.shared.infrastructure.api.deps import (
    Principal,
    get_categoria_use_cases,
    get_etiqueta_use_cases,
    get_marca_use_cases,
    get_producto_imagen_use_cases,
    get_producto_relacion_use_cases,
    get_producto_use_cases,
    get_producto_variante_use_cases,
    get_tenant_id_publico,
    require_admin,
    require_staff,
)

router = APIRouter(prefix="/catalogo", tags=["catalogo"])


def _producto_resp(dto: ProductoDTO) -> ProductoResponse:
    return ProductoResponse(**dto.__dict__)


def _detalle_resp(d: ProductoDetalleDTO) -> ProductoDetalleResponse:
    return ProductoDetalleResponse(
        **d.producto.__dict__,
        descripcion=d.descripcion,
        descripcion_corta=d.descripcion_corta,
        imagenes=[ImagenResponse(**i.__dict__) for i in d.imagenes],
        variantes=[VarianteResponse(**v.__dict__) for v in d.variantes],
        etiquetas=[EtiquetaResponse(**e.__dict__) for e in d.etiquetas],
    )


# ─────────── Productos ───────────
@router.get("/productos", response_model=list[ProductoResponse])
async def listar_productos(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    q: str | None = Query(None, description="Búsqueda full-text"),
    categoria_id: UUID | None = None,
    etiqueta: str | None = Query(None, description="slug de etiqueta"),
    tipo: str | None = None,
    destacado: bool | None = None,
    limit: int = 50,
    offset: int = 0,
    uc=Depends(get_producto_use_cases),
) -> list[ProductoResponse]:
    filtros = FiltrosProducto(
        categoria_id=categoria_id, etiqueta_slug=etiqueta, tipo=tipo,
        destacado=destacado, solo_activos=True, busqueda=q, limit=limit, offset=offset,
    )
    productos = await uc.listar(tenant_id=tenant_id, filtros=filtros)
    return [_producto_resp(p) for p in productos]


@router.get("/admin/productos", response_model=list[ProductoResponse])
async def listar_productos_admin(
    principal: Principal = Depends(require_staff),
    q: str | None = Query(None, description="Búsqueda full-text"),
    categoria_id: UUID | None = None,
    tipo: str | None = None,
    limit: int = 200,
    offset: int = 0,
    uc=Depends(get_producto_use_cases),
) -> list[ProductoResponse]:
    """Listado para staff (dashboard): incluye productos inactivos."""
    filtros = FiltrosProducto(
        categoria_id=categoria_id, tipo=tipo, solo_activos=False,
        busqueda=q, limit=limit, offset=offset,
    )
    productos = await uc.listar(tenant_id=principal.tenant_id, filtros=filtros)
    return [_producto_resp(p) for p in productos]


@router.get("/productos/{slug}", response_model=ProductoDetalleResponse)
async def obtener_producto(
    slug: str,
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_producto_use_cases),
) -> ProductoDetalleResponse:
    return _detalle_resp(await uc.obtener(tenant_id=tenant_id, slug=slug))


@router.post(
    "/productos", response_model=ProductoResponse, status_code=status.HTTP_201_CREATED
)
async def crear_producto(
    payload: CrearProductoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_use_cases),
) -> ProductoResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return _producto_resp(dto)


@router.put("/productos/{producto_id}", response_model=ProductoResponse)
async def editar_producto(
    producto_id: UUID,
    payload: EditarProductoRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_use_cases),
) -> ProductoResponse:
    dto = await uc.editar(
        tenant_id=principal.tenant_id, producto_id=producto_id, **payload.model_dump()
    )
    return _producto_resp(dto)


@router.patch("/productos/{producto_id}/toggle", response_model=ProductoResponse)
async def toggle_producto(
    producto_id: UUID,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_producto_use_cases),
) -> ProductoResponse:
    dto = await uc.toggle_activo(tenant_id=principal.tenant_id, producto_id=producto_id)
    return _producto_resp(dto)


# ─────────── Imágenes ───────────
@router.post(
    "/productos/{producto_id}/imagenes",
    response_model=ImagenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Sube una imagen del producto (multipart) y la guarda en Cloudinary",
)
async def agregar_imagen(
    producto_id: UUID,
    archivo: UploadFile = File(...),
    alt_text: str | None = Form(None),
    es_principal: bool = Form(False),
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_imagen_use_cases),
) -> ImagenResponse:
    contenido = await archivo.read()
    dto = await uc.agregar_archivo(
        tenant_id=principal.tenant_id,
        producto_id=producto_id,
        content=contenido,
        filename=archivo.filename or "imagen",
        alt_text=alt_text,
        es_principal=es_principal,
    )
    return ImagenResponse(**dto.__dict__)


@router.patch(
    "/productos/{producto_id}/imagenes/orden",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def reordenar_imagenes(
    producto_id: UUID,
    payload: ReordenarImagenesRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_imagen_use_cases),
) -> None:
    await uc.reordenar(
        tenant_id=principal.tenant_id,
        producto_id=producto_id,
        orden=[(i.imagen_id, i.orden) for i in payload.items],
    )


@router.delete(
    "/productos/{producto_id}/imagenes/{imagen_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_imagen(
    producto_id: UUID,
    imagen_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_imagen_use_cases),
) -> None:
    await uc.eliminar(tenant_id=principal.tenant_id, imagen_id=imagen_id)


# ─────────── Variantes ───────────
@router.post(
    "/productos/{producto_id}/variantes",
    response_model=VarianteResponse,
    status_code=status.HTTP_201_CREATED,
)
async def agregar_variante(
    producto_id: UUID,
    payload: AgregarVarianteRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_variante_use_cases),
) -> VarianteResponse:
    dto = await uc.agregar(
        tenant_id=principal.tenant_id, producto_id=producto_id, **payload.model_dump()
    )
    return VarianteResponse(**dto.__dict__)


@router.put(
    "/productos/{producto_id}/variantes/{variante_id}",
    response_model=VarianteResponse,
)
async def editar_variante(
    producto_id: UUID,
    variante_id: UUID,
    payload: EditarVarianteRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_variante_use_cases),
) -> VarianteResponse:
    dto = await uc.editar(
        tenant_id=principal.tenant_id, variante_id=variante_id, **payload.model_dump()
    )
    return VarianteResponse(**dto.__dict__)


# ─────────── Relaciones ───────────
@router.post(
    "/productos/{producto_id}/relaciones", status_code=status.HTTP_201_CREATED
)
async def agregar_relacion(
    producto_id: UUID,
    payload: AgregarRelacionRequest,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_relacion_use_cases),
) -> dict:
    relacion_id = await uc.agregar(
        tenant_id=principal.tenant_id, producto_id=producto_id, **payload.model_dump()
    )
    return {"id": str(relacion_id)}


@router.delete(
    "/productos/{producto_id}/relaciones/{relacion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def eliminar_relacion(
    producto_id: UUID,
    relacion_id: UUID,
    principal: Principal = Depends(require_staff),
    uc=Depends(get_producto_relacion_use_cases),
) -> None:
    await uc.eliminar(tenant_id=principal.tenant_id, relacion_id=relacion_id)


@router.get(
    "/productos/{producto_id}/recomendaciones", response_model=list[ProductoResponse]
)
async def recomendaciones(
    producto_id: UUID,
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_producto_relacion_use_cases),
) -> list[ProductoResponse]:
    productos = await uc.recomendaciones(tenant_id=tenant_id, producto_id=producto_id)
    return [_producto_resp(p) for p in productos]


# ─────────── Categorías / Marcas / Etiquetas ───────────
@router.get("/categorias", response_model=list[CategoriaResponse])
async def listar_categorias(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_categoria_use_cases),
) -> list[CategoriaResponse]:
    cats = await uc.listar(tenant_id=tenant_id)
    return [CategoriaResponse(**c.__dict__) for c in cats]


@router.post(
    "/categorias", response_model=CategoriaResponse, status_code=status.HTTP_201_CREATED
)
async def crear_categoria(
    payload: CrearCategoriaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_categoria_use_cases),
) -> CategoriaResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return CategoriaResponse(**dto.__dict__)


@router.get("/marcas", response_model=list[MarcaResponse])
async def listar_marcas(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_marca_use_cases),
) -> list[MarcaResponse]:
    marcas = await uc.listar(tenant_id=tenant_id)
    return [MarcaResponse(**m.__dict__) for m in marcas]


@router.post(
    "/marcas", response_model=MarcaResponse, status_code=status.HTTP_201_CREATED
)
async def crear_marca(
    payload: CrearMarcaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_marca_use_cases),
) -> MarcaResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return MarcaResponse(**dto.__dict__)


@router.get("/etiquetas", response_model=list[EtiquetaResponse])
async def listar_etiquetas(
    tenant_id: UUID = Depends(get_tenant_id_publico),
    uc=Depends(get_etiqueta_use_cases),
) -> list[EtiquetaResponse]:
    etiquetas = await uc.listar(tenant_id=tenant_id)
    return [EtiquetaResponse(**e.__dict__) for e in etiquetas]


@router.post(
    "/etiquetas", response_model=EtiquetaResponse, status_code=status.HTTP_201_CREATED
)
async def crear_etiqueta(
    payload: CrearEtiquetaRequest,
    principal: Principal = Depends(require_admin),
    uc=Depends(get_etiqueta_use_cases),
) -> EtiquetaResponse:
    dto = await uc.crear(tenant_id=principal.tenant_id, **payload.model_dump())
    return EtiquetaResponse(**dto.__dict__)
