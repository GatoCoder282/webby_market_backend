"""Use cases standalone del módulo inventario (capa application).

Gestionan su propia transacción (commit) y reutilizan InventarioService. Las
operaciones reservar/liberar/confirmar_salida las invoca pedidos dentro de su
propia UoW (no se exponen como use cases independientes).
"""

from __future__ import annotations

from uuid import UUID

from src.modules.inventario.application.dtos import InventarioDTO, MovimientoDTO
from src.modules.inventario.application.services import InventarioService
from src.modules.inventario.application.unit_of_work import InventarioUnitOfWork
from src.modules.inventario.domain.ports import FiltrosMovimiento
from src.shared.domain.exceptions import NotFoundError, ValidationError


async def _almacen_principal_id(uow: InventarioUnitOfWork, almacen_id: UUID | None) -> UUID:
    if almacen_id is not None:
        return almacen_id
    almacen = await uow.almacenes.get_principal()
    if almacen is None:
        raise NotFoundError("No hay un almacén configurado para el tenant.")
    return almacen.id


class AjustarStockUseCase:
    def __init__(self, uow: InventarioUnitOfWork, service: InventarioService) -> None:
        self._uow = uow
        self._service = service

    async def execute(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        cantidad: int,
        motivo: str,
        usuario_id: UUID | None = None,
        variante_id: UUID | None = None,
        almacen_id: UUID | None = None,
    ) -> InventarioDTO:
        if cantidad == 0:
            raise ValidationError("La cantidad del ajuste no puede ser cero.")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            almacen = await _almacen_principal_id(uow, almacen_id)
            inv = await self._service.ajustar(
                uow, tenant_id=tenant_id, producto_id=producto_id, almacen_id=almacen,
                delta=cantidad, variante_id=variante_id, usuario_id=usuario_id,
                motivo=motivo,
            )
            await uow.commit()
            return InventarioDTO.from_entity(inv)


class RegistrarEntradaUseCase:
    def __init__(self, uow: InventarioUnitOfWork, service: InventarioService) -> None:
        self._uow = uow
        self._service = service

    async def execute(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        cantidad: int,
        motivo: str | None = None,
        usuario_id: UUID | None = None,
        variante_id: UUID | None = None,
        almacen_id: UUID | None = None,
    ) -> InventarioDTO:
        if cantidad <= 0:
            raise ValidationError("La cantidad de entrada debe ser positiva.")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            almacen = await _almacen_principal_id(uow, almacen_id)
            inv = await self._service.entrada(
                uow, tenant_id=tenant_id, producto_id=producto_id, almacen_id=almacen,
                cantidad=cantidad, variante_id=variante_id, usuario_id=usuario_id,
                motivo=motivo,
            )
            await uow.commit()
            return InventarioDTO.from_entity(inv)


class ObtenerStockUseCase:
    def __init__(self, uow: InventarioUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, producto_id: UUID) -> list[InventarioDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [
                InventarioDTO.from_entity(inv)
                for inv in await uow.inventario.list_by_producto(producto_id)
            ]


class ListarMovimientosUseCase:
    def __init__(self, uow: InventarioUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID | None = None,
        tipo: str | None = None,
    ) -> list[MovimientoDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            movimientos = await uow.inventario.list_movimientos(
                FiltrosMovimiento(producto_id=producto_id, tipo=tipo)
            )
            return [MovimientoDTO.from_entity(m) for m in movimientos]


class ProductosConStockBajoUseCase:
    def __init__(self, uow: InventarioUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID) -> list[InventarioDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [
                InventarioDTO.from_entity(inv)
                for inv in await uow.inventario.list_stock_bajo()
            ]
