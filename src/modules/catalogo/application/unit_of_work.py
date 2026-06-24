"""Protocol de UoW para el módulo catálogo (capa application)."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.modules.catalogo.domain.ports import (
    CategoriaRepository,
    EtiquetaRepository,
    MarcaRepository,
    ProductoRepository,
)


class CatalogoUnitOfWork(Protocol):
    productos: ProductoRepository
    categorias: CategoriaRepository
    marcas: MarcaRepository
    etiquetas: EtiquetaRepository

    async def commit(self) -> None: ...
    async def rollback(self) -> None: ...
    async def set_tenant(self, tenant_id: UUID | str) -> None: ...
    async def __aenter__(self) -> "CatalogoUnitOfWork": ...
    async def __aexit__(self, exc_type, exc, tb) -> None: ...
