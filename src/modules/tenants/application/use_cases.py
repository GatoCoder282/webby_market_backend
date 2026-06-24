"""Use cases del módulo tenants (capa application)."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from src.modules.tenants.application.dtos import TenantDTO
from src.modules.tenants.application.unit_of_work import TenantUnitOfWork
from src.modules.tenants.domain.entities import MODULOS, Tenant, TenantModulo
from src.shared.domain.exceptions import ConflictError, NotFoundError, ValidationError


class CrearTenantUseCase:
    """Alta de un tenant nuevo + activación de módulos. Usado en el bootstrap/seed.

    La tabla `tenants` no lleva RLS, por lo que el insert del tenant no requiere
    contexto; para los `tenant_modulos` (sí con RLS) se fija el contexto al nuevo id.
    """

    def __init__(self, uow: TenantUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        nombre: str,
        slug: str,
        plan: str = "free",
        estado: str = "trial",
        modulos: Sequence[str] = (),
    ) -> TenantDTO:
        modulos_invalidos = [m for m in modulos if m not in MODULOS]
        if modulos_invalidos:
            raise ValidationError(f"Módulos inválidos: {modulos_invalidos}")

        async with self._uow as uow:
            if await uow.tenants.get_by_slug(slug) is not None:
                raise ConflictError(f"Ya existe un tenant con slug '{slug}'")

            tenant = Tenant(nombre=nombre, slug=slug, plan=plan, estado=estado)
            await uow.tenants.add(tenant)

            await uow.set_tenant(tenant.id)
            for modulo in modulos:
                await uow.tenants.add_modulo(
                    TenantModulo(tenant_id=tenant.id, modulo=modulo)
                )

            await uow.commit()
            return TenantDTO.from_entity(tenant)


class ObtenerTenantUseCase:
    def __init__(self, uow: TenantUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, tenant_id: UUID) -> TenantDTO:
        async with self._uow as uow:
            tenant = await uow.tenants.get_by_id(tenant_id)
            if tenant is None:
                raise NotFoundError("Tenant no encontrado")
            return TenantDTO.from_entity(tenant)
