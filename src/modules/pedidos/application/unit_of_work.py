"""Protocol de UoW para el módulo pedidos (capa application).

Pedidos orquesta varios módulos en UNA transacción (Unit of Work): catálogo
(snapshot), precios (Strategy), inventario (reserva/salida), CRM (cliente),
organizacion (almacén) y tenants (nombre para el mensaje de WhatsApp).
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.crm.domain.ports import ClienteRepository
from src.modules.catalogo.domain.ports import ProductoRepository
from src.modules.inventario.domain.ports import InventarioRepository
from src.modules.organizacion.domain.ports import AlmacenRepository
from src.modules.pedidos.domain.ports import PedidoRepository
from src.modules.precios.domain.ports import PreciosRepository
from src.modules.tenants.domain.ports import TenantRepository


class PedidoUnitOfWork(Protocol):
    pedidos: PedidoRepository
    productos: ProductoRepository
    clientes: ClienteRepository
    inventario: InventarioRepository
    almacenes: AlmacenRepository
    precios: PreciosRepository
    tenants: TenantRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "PedidoUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
