"""Strategy Pattern de precios (capa infrastructure).

Implementaciones concretas del port PrecioStrategy + el PrecioResolver que
selecciona la estrategia según el tipo de cliente. Resuelven leyendo el
PreciosRepository (ligado a la transacción actual vía el UoW).
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from src.modules.precios.application.unit_of_work import PreciosUnitOfWork
from src.modules.precios.domain.ports import PreciosRepository
from src.shared.domain.ports.precio_strategy import PrecioResolver, PrecioStrategy


class PrecioPublicoStrategy(PrecioStrategy):
    """Resuelve el precio de la lista marcada como es_default."""

    def __init__(self, repo: PreciosRepository) -> None:
        self._repo = repo

    async def obtener(
        self, producto_id: UUID, variante_id: UUID | None = None
    ) -> Decimal | None:
        lista = await self._repo.get_default_lista()
        if lista is None:
            return None
        precio = await self._repo.get_precio(lista.id, producto_id, variante_id)
        return precio.precio if precio is not None else None


class PrecioProfesionalStrategy(PrecioStrategy):
    """Resuelve el precio de la lista asignada al cliente; si no hay, cae a default."""

    def __init__(self, repo: PreciosRepository, lista_id: UUID | None) -> None:
        self._repo = repo
        self._lista_id = lista_id

    async def obtener(
        self, producto_id: UUID, variante_id: UUID | None = None
    ) -> Decimal | None:
        if self._lista_id is not None:
            precio = await self._repo.get_precio(self._lista_id, producto_id, variante_id)
            if precio is not None:
                return precio.precio
        # fallback a la lista default
        lista = await self._repo.get_default_lista()
        if lista is None:
            return None
        precio = await self._repo.get_precio(lista.id, producto_id, variante_id)
        return precio.precio if precio is not None else None


class PrecioResolverSQL(PrecioResolver):
    """Selecciona la estrategia según el tipo de cliente. Lee uow.precios (misma
    transacción). El tenant debe estar fijado antes de invocar."""

    def __init__(self, uow: PreciosUnitOfWork) -> None:
        self._uow = uow

    async def precio_para(
        self,
        *,
        producto_id: UUID,
        variante_id: UUID | None = None,
        tipo_cliente: str = "publico",
        cliente_id: UUID | None = None,
    ) -> Decimal | None:
        repo = self._uow.precios
        if tipo_cliente == "profesional":
            lista_id = (
                await repo.get_lista_asignada(cliente_id) if cliente_id else None
            )
            estrategia: PrecioStrategy = PrecioProfesionalStrategy(repo, lista_id)
        else:
            estrategia = PrecioPublicoStrategy(repo)
        return await estrategia.obtener(producto_id, variante_id)
