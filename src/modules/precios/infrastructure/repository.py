"""Repositorio SQLAlchemy del módulo precios (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select, update

from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.modules.precios.domain.ports import PreciosRepository
from src.modules.precios.infrastructure.models import (
    ClienteListaPreciosModel,
    ListaDePreciosModel,
    PrecioModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _lista(m: ListaDePreciosModel) -> ListaDePrecios:
    return ListaDePrecios(
        id=m.id, tenant_id=m.tenant_id, nombre=m.nombre, es_default=m.es_default,
        tipo_cliente=m.tipo_cliente, moneda=m.moneda, activa=m.activa,
    )


def _precio(m: PrecioModel) -> Precio:
    return Precio(
        id=m.id, tenant_id=m.tenant_id, producto_id=m.producto_id,
        variante_id=m.variante_id, lista_precios_id=m.lista_precios_id,
        precio=m.precio, precio_comparacion=m.precio_comparacion, activo=m.activo,
        valido_desde=m.valido_desde, valido_hasta=m.valido_hasta,
    )


class PreciosRepositorySQLAlchemy(SQLAlchemyRepository, PreciosRepository):
    def _scope(self, stmt, model):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(model.tenant_id == self._tenant_id)
        return stmt

    # ── listas ──
    async def add_lista(self, lista: ListaDePrecios) -> None:
        self._session.add(ListaDePreciosModel(
            id=lista.id, tenant_id=lista.tenant_id, nombre=lista.nombre,
            es_default=lista.es_default, tipo_cliente=lista.tipo_cliente,
            moneda=lista.moneda, activa=lista.activa,
        ))
        await self._session.flush()

    async def get_lista(self, lista_id: UUID) -> ListaDePrecios | None:
        stmt = self._scope(
            select(ListaDePreciosModel).where(ListaDePreciosModel.id == lista_id),
            ListaDePreciosModel,
        )
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _lista(m) if m is not None else None

    async def get_default_lista(self) -> ListaDePrecios | None:
        stmt = self._scope(
            select(ListaDePreciosModel).where(
                ListaDePreciosModel.es_default.is_(True),
                ListaDePreciosModel.activa.is_(True),
            ),
            ListaDePreciosModel,
        )
        m = (await self._session.execute(stmt)).scalars().first()
        return _lista(m) if m is not None else None

    async def listar_listas(self) -> list[ListaDePrecios]:
        stmt = self._scope(select(ListaDePreciosModel), ListaDePreciosModel).order_by(
            ListaDePreciosModel.nombre.asc()
        )
        return [_lista(m) for m in (await self._session.execute(stmt)).scalars()]

    async def update_lista(self, lista: ListaDePrecios) -> None:
        await self._session.merge(ListaDePreciosModel(
            id=lista.id, tenant_id=lista.tenant_id, nombre=lista.nombre,
            es_default=lista.es_default, tipo_cliente=lista.tipo_cliente,
            moneda=lista.moneda, activa=lista.activa,
        ))
        await self._session.flush()

    async def unset_default_listas(self) -> None:
        await self._session.execute(
            self._scope(update(ListaDePreciosModel), ListaDePreciosModel).values(
                es_default=False
            )
        )

    # ── precios ──
    async def upsert_precio(self, precio: Precio) -> None:
        cond = [
            PrecioModel.producto_id == precio.producto_id,
            PrecioModel.lista_precios_id == precio.lista_precios_id,
        ]
        if precio.variante_id is None:
            cond.append(PrecioModel.variante_id.is_(None))
        else:
            cond.append(PrecioModel.variante_id == precio.variante_id)
        stmt = self._scope(select(PrecioModel).where(*cond), PrecioModel)
        existente = (await self._session.execute(stmt)).scalar_one_or_none()
        if existente is not None:
            existente.precio = precio.precio
            existente.precio_comparacion = precio.precio_comparacion
            existente.activo = precio.activo
            existente.valido_desde = precio.valido_desde
            existente.valido_hasta = precio.valido_hasta
        else:
            self._session.add(PrecioModel(
                id=precio.id, tenant_id=precio.tenant_id, producto_id=precio.producto_id,
                variante_id=precio.variante_id, lista_precios_id=precio.lista_precios_id,
                precio=precio.precio, precio_comparacion=precio.precio_comparacion,
                activo=precio.activo, valido_desde=precio.valido_desde,
                valido_hasta=precio.valido_hasta,
            ))
        await self._session.flush()

    async def get_precio(
        self, lista_id: UUID, producto_id: UUID, variante_id: UUID | None
    ) -> Precio | None:
        ahora = datetime.now(timezone.utc)
        cond = [
            PrecioModel.lista_precios_id == lista_id,
            PrecioModel.producto_id == producto_id,
            PrecioModel.activo.is_(True),
        ]
        if variante_id is None:
            cond.append(PrecioModel.variante_id.is_(None))
        else:
            cond.append(PrecioModel.variante_id == variante_id)
        stmt = self._scope(select(PrecioModel).where(*cond), PrecioModel)
        for m in (await self._session.execute(stmt)).scalars():
            if _precio(m).vigente(ahora):
                return _precio(m)
        return None

    async def listar_por_producto(self, producto_id: UUID) -> list[Precio]:
        stmt = self._scope(
            select(PrecioModel).where(PrecioModel.producto_id == producto_id),
            PrecioModel,
        )
        return [_precio(m) for m in (await self._session.execute(stmt)).scalars()]

    # ── asignación cliente→lista ──
    async def get_lista_asignada(self, cliente_id: UUID) -> UUID | None:
        stmt = self._scope(
            select(ClienteListaPreciosModel.lista_precios_id).where(
                ClienteListaPreciosModel.cliente_id == cliente_id
            ),
            ClienteListaPreciosModel,
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def asignar_lista_a_cliente(self, cliente_id: UUID, lista_id: UUID) -> None:
        await self._session.execute(
            self._scope(
                delete(ClienteListaPreciosModel).where(
                    ClienteListaPreciosModel.cliente_id == cliente_id
                ),
                ClienteListaPreciosModel,
            )
        )
        self._session.add(ClienteListaPreciosModel(
            tenant_id=self._tenant_id, cliente_id=cliente_id, lista_precios_id=lista_id,
        ))
        await self._session.flush()
