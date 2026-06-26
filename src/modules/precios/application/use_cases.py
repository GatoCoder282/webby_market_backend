"""Use cases del módulo precios (capa application)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.modules.precios.application.dtos import ListaDePreciosDTO, PrecioDTO
from src.modules.precios.application.unit_of_work import PreciosUnitOfWork
from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.shared.domain.exceptions import NotFoundError, ValidationError
from src.shared.domain.ports.precio_strategy import PrecioResolver

_TIPOS_CLIENTE_LISTA = ("publico", "profesional")


def _validar_tipo_cliente(tipo: str | None) -> str | None:
    """Normaliza y valida el tipo de cliente de una lista (publico|profesional|None)."""
    if tipo is None:
        return None
    t = tipo.strip().lower()
    if t == "":
        return None
    if t not in _TIPOS_CLIENTE_LISTA:
        raise ValidationError(
            f"tipo_cliente inválido: {tipo!r}. Use 'publico' o 'profesional'."
        )
    return t


class ListaDePreciosUseCases:
    def __init__(self, uow: PreciosUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self,
        *,
        tenant_id: UUID,
        nombre: str,
        es_default: bool = False,
        tipo_cliente: str | None = None,
        moneda: str = "BOB",
    ) -> ListaDePreciosDTO:
        tipo_cliente = _validar_tipo_cliente(tipo_cliente)
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if es_default:
                await uow.precios.unset_default_listas()  # invariante: una sola default
            lista = ListaDePrecios(
                tenant_id=tenant_id, nombre=nombre.strip(),
                es_default=es_default, tipo_cliente=tipo_cliente, moneda=moneda,
            )
            await uow.precios.add_lista(lista)
            await uow.commit()
            return ListaDePreciosDTO.from_entity(lista)

    async def editar(
        self,
        *,
        tenant_id: UUID,
        lista_id: UUID,
        nombre: str | None = None,
        es_default: bool | None = None,
        tipo_cliente: str | None = None,
        activa: bool | None = None,
    ) -> ListaDePreciosDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            lista = await uow.precios.get_lista(lista_id)
            if lista is None:
                raise NotFoundError("Lista de precios no encontrada.")
            if nombre is not None:
                lista.nombre = nombre.strip()
            if tipo_cliente is not None:
                lista.tipo_cliente = _validar_tipo_cliente(tipo_cliente)
            if activa is not None:
                lista.activa = activa
            if es_default is not None:
                if es_default:
                    await uow.precios.unset_default_listas()
                lista.es_default = es_default
            await uow.precios.update_lista(lista)
            await uow.commit()
            return ListaDePreciosDTO.from_entity(lista)

    async def listar(self, *, tenant_id: UUID) -> list[ListaDePreciosDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [
                ListaDePreciosDTO.from_entity(lista)
                for lista in await uow.precios.listar_listas()
            ]


class PrecioUseCases:
    def __init__(self, uow: PreciosUnitOfWork) -> None:
        self._uow = uow

    async def set_precio(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        lista_precios_id: UUID,
        precio: Decimal,
        variante_id: UUID | None = None,
        precio_comparacion: Decimal | None = None,
        valido_desde: datetime | None = None,
        valido_hasta: datetime | None = None,
    ) -> PrecioDTO:
        if precio < 0:
            raise ValidationError("El precio no puede ser negativo.")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.precios.get_lista(lista_precios_id) is None:
                raise NotFoundError("Lista de precios no encontrada.")
            entidad = Precio(
                tenant_id=tenant_id, producto_id=producto_id, variante_id=variante_id,
                lista_precios_id=lista_precios_id, precio=precio,
                precio_comparacion=precio_comparacion,
                valido_desde=valido_desde, valido_hasta=valido_hasta,
            )
            await uow.precios.upsert_precio(entidad)
            await uow.commit()
            return PrecioDTO.from_entity(entidad)

    async def listar_por_producto(
        self, *, tenant_id: UUID, producto_id: UUID
    ) -> list[PrecioDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [
                PrecioDTO.from_entity(p)
                for p in await uow.precios.listar_por_producto(producto_id)
            ]


class ObtenerPrecioParaClienteUseCase:
    """Devuelve el precio correcto aplicando la Strategy según el tipo de cliente."""

    def __init__(self, uow: PreciosUnitOfWork, resolver: PrecioResolver) -> None:
        self._uow = uow
        self._resolver = resolver

    async def execute(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        variante_id: UUID | None = None,
        tipo_cliente: str = "publico",
        cliente_id: UUID | None = None,
    ) -> Decimal | None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return await self._resolver.precio_para(
                producto_id=producto_id, variante_id=variante_id,
                tipo_cliente=tipo_cliente, cliente_id=cliente_id,
            )
