"""Repositorios SQLAlchemy del módulo ecommerce (capa infrastructure)."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import delete, select, update

from src.modules.ecommerce.domain.entities import (
    Carrito,
    CarritoItem,
    CuentaClienteWeb,
    TokenCuentaWeb,
)
from src.modules.ecommerce.domain.ports import (
    CarritoRepository,
    CuentaClienteWebRepository,
    TokenCuentaWebRepository,
)
from src.modules.ecommerce.infrastructure.models import (
    CarritoModel,
    CuentaClienteWebModel,
    TokenCuentaWebModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _cuenta(m: CuentaClienteWebModel) -> CuentaClienteWeb:
    return CuentaClienteWeb(
        id=m.id, email=m.email, password_hash=m.password_hash, verificado=m.verificado,
        activo=m.activo, nombre=m.nombre, telefono=m.telefono,
        ultimo_login=m.ultimo_login, proveedor_oauth=m.proveedor_oauth,
        oauth_id=m.oauth_id, tipo_declarado=m.tipo_declarado,
        datos_profesionales=m.datos_profesionales, creado_en=m.creado_en,
    )


class CuentaClienteWebRepositorySQLAlchemy(
    SQLAlchemyRepository, CuentaClienteWebRepository
):
    """Tabla GLOBAL: sin filtro por tenant (no tiene tenant_id ni RLS)."""

    async def add(self, cuenta: CuentaClienteWeb) -> None:
        self._session.add(CuentaClienteWebModel(
            id=cuenta.id, email=cuenta.email, password_hash=cuenta.password_hash,
            verificado=cuenta.verificado, activo=cuenta.activo, nombre=cuenta.nombre,
            telefono=cuenta.telefono, ultimo_login=cuenta.ultimo_login,
            proveedor_oauth=cuenta.proveedor_oauth, oauth_id=cuenta.oauth_id,
            tipo_declarado=cuenta.tipo_declarado,
            datos_profesionales=cuenta.datos_profesionales,
        ))
        await self._session.flush()

    async def get_by_id(self, cuenta_id: UUID) -> CuentaClienteWeb | None:
        m = await self._session.get(CuentaClienteWebModel, cuenta_id)
        return _cuenta(m) if m is not None else None

    async def get_by_email(self, email: str) -> CuentaClienteWeb | None:
        stmt = select(CuentaClienteWebModel).where(
            CuentaClienteWebModel.email == email
        )
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _cuenta(m) if m is not None else None

    async def update(self, cuenta: CuentaClienteWeb) -> None:
        await self._session.merge(CuentaClienteWebModel(
            id=cuenta.id, email=cuenta.email, password_hash=cuenta.password_hash,
            verificado=cuenta.verificado, activo=cuenta.activo, nombre=cuenta.nombre,
            telefono=cuenta.telefono, ultimo_login=cuenta.ultimo_login,
            proveedor_oauth=cuenta.proveedor_oauth, oauth_id=cuenta.oauth_id,
            tipo_declarado=cuenta.tipo_declarado,
            datos_profesionales=cuenta.datos_profesionales,
        ))
        await self._session.flush()


class TokenCuentaWebRepositorySQLAlchemy(
    SQLAlchemyRepository, TokenCuentaWebRepository
):
    async def add(self, token: TokenCuentaWeb) -> None:
        self._session.add(TokenCuentaWebModel(
            id=token.id, cuenta_cliente_id=token.cuenta_cliente_id,
            proposito=token.proposito, token_hash=token.token_hash,
            expira_en=token.expira_en, usado=token.usado,
        ))
        await self._session.flush()

    async def get_by_hash(self, token_hash: str) -> TokenCuentaWeb | None:
        stmt = select(TokenCuentaWebModel).where(
            TokenCuentaWebModel.token_hash == token_hash
        )
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        if m is None:
            return None
        return TokenCuentaWeb(
            id=m.id, cuenta_cliente_id=m.cuenta_cliente_id, proposito=m.proposito,
            token_hash=m.token_hash, expira_en=m.expira_en, usado=m.usado,
        )

    async def marcar_usado(self, token_id: UUID) -> None:
        await self._session.execute(
            update(TokenCuentaWebModel)
            .where(TokenCuentaWebModel.id == token_id)
            .values(usado=True)
        )


def _item_to_dict(it: CarritoItem) -> dict:
    return {
        "producto_id": str(it.producto_id),
        "variante_id": str(it.variante_id) if it.variante_id else None,
        "cantidad": it.cantidad,
        "nombre_snapshot": it.nombre_snapshot,
        "precio_snapshot": str(it.precio_snapshot) if it.precio_snapshot is not None else None,
    }


def _dict_to_item(d: dict) -> CarritoItem:
    return CarritoItem(
        producto_id=UUID(d["producto_id"]),
        variante_id=UUID(d["variante_id"]) if d.get("variante_id") else None,
        cantidad=int(d["cantidad"]),
        nombre_snapshot=d.get("nombre_snapshot"),
        precio_snapshot=Decimal(d["precio_snapshot"]) if d.get("precio_snapshot") else None,
    )


def _carrito(m: CarritoModel) -> Carrito:
    return Carrito(
        id=m.id, tenant_id=m.tenant_id, cuenta_cliente_id=m.cuenta_cliente_id,
        session_id=m.session_id, items=[_dict_to_item(d) for d in (m.items or [])],
        creado_en=m.creado_en,
    )


class CarritoRepositorySQLAlchemy(SQLAlchemyRepository, CarritoRepository):
    def _scope(self, stmt):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(CarritoModel.tenant_id == self._tenant_id)
        return stmt

    async def get_by_cuenta(self, cuenta_cliente_id: UUID) -> Carrito | None:
        stmt = self._scope(
            select(CarritoModel).where(
                CarritoModel.cuenta_cliente_id == cuenta_cliente_id
            )
        )
        m = (await self._session.execute(stmt)).scalars().first()
        return _carrito(m) if m is not None else None

    async def get_by_session(self, session_id: str) -> Carrito | None:
        stmt = self._scope(
            select(CarritoModel).where(CarritoModel.session_id == session_id)
        )
        m = (await self._session.execute(stmt)).scalars().first()
        return _carrito(m) if m is not None else None

    async def add(self, carrito: Carrito) -> None:
        self._session.add(CarritoModel(
            id=carrito.id, tenant_id=carrito.tenant_id,
            cuenta_cliente_id=carrito.cuenta_cliente_id, session_id=carrito.session_id,
            items=[_item_to_dict(i) for i in carrito.items],
        ))
        await self._session.flush()

    async def update(self, carrito: Carrito) -> None:
        await self._session.merge(CarritoModel(
            id=carrito.id, tenant_id=carrito.tenant_id,
            cuenta_cliente_id=carrito.cuenta_cliente_id, session_id=carrito.session_id,
            items=[_item_to_dict(i) for i in carrito.items],
        ))
        await self._session.flush()

    async def delete(self, carrito_id: UUID) -> None:
        await self._session.execute(
            self._scope(delete(CarritoModel).where(CarritoModel.id == carrito_id))
        )
