"""Protocol de Unit of Work para los use cases de ecommerce (capa application)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.catalogo.domain.ports import ProductoRepository
from src.modules.crm.domain.ports import ClienteRepository
from src.modules.ecommerce.domain.ports import (
    CarritoRepository,
    CuentaClienteWebRepository,
    TokenCuentaWebRepository,
)
from src.modules.inventario.domain.ports import InventarioRepository
from src.modules.organizacion.domain.ports import AlmacenRepository
from src.modules.pedidos.domain.ports import PedidoRepository
from src.modules.usuarios.domain.ports import UsuarioRepository


class EcommerceUnitOfWork(Protocol):
    cuentas_web: CuentaClienteWebRepository
    tokens_cuenta_web: TokenCuentaWebRepository
    carritos: CarritoRepository
    clientes: ClienteRepository
    productos: ProductoRepository
    inventario: InventarioRepository
    almacenes: AlmacenRepository
    pedidos: PedidoRepository
    usuarios: UsuarioRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "EcommerceUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
