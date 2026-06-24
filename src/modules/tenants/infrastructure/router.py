"""Router FastAPI del módulo tenants (capa infrastructure) — mínimo en Parte 1."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from src.modules.tenants.infrastructure.schemas import TenantResponse
from src.shared.infrastructure.api.deps import (
    Principal,
    get_obtener_tenant_use_case,
    require_staff,
)

router = APIRouter(prefix="/tenants", tags=["tenants"])


@router.get("/me", response_model=TenantResponse)
async def obtener_tenant_actual(
    principal: Principal = Depends(require_staff),
    use_case=Depends(get_obtener_tenant_use_case),
) -> TenantResponse:
    dto = await use_case.execute(principal.tenant_id)
    return TenantResponse(
        id=dto.id, nombre=dto.nombre, slug=dto.slug, plan=dto.plan, estado=dto.estado
    )
