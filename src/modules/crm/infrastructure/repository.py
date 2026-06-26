"""Repositorio SQLAlchemy del módulo CRM (capa infrastructure)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import delete, or_, select, update

from src.modules.crm.domain.entities import (
    Cliente,
    ClienteContacto,
    ClienteDireccion,
    Segmento,
)
from src.modules.crm.domain.ports import (
    ClienteRepository,
    FiltrosCliente,
    SegmentoRepository,
)
from src.modules.crm.infrastructure.models import (
    ClienteContactoModel,
    ClienteDireccionModel,
    ClienteModel,
    ClienteSegmentoModel,
    SegmentoModel,
)
from src.shared.infrastructure.persistence.repository import SQLAlchemyRepository


def _direccion(m: ClienteDireccionModel) -> ClienteDireccion:
    return ClienteDireccion(
        id=m.id, tenant_id=m.tenant_id, cliente_id=m.cliente_id,
        direccion_completa=m.direccion_completa, nombre=m.nombre, ciudad=m.ciudad,
        es_principal=m.es_principal,
    )


def _contacto(m: ClienteContactoModel) -> ClienteContacto:
    return ClienteContacto(
        id=m.id, tenant_id=m.tenant_id, cliente_id=m.cliente_id, nombre=m.nombre,
        cargo=m.cargo, email=m.email, telefono=m.telefono, es_principal=m.es_principal,
    )


def _segmento(m: SegmentoModel) -> Segmento:
    return Segmento(
        id=m.id, tenant_id=m.tenant_id, nombre=m.nombre, descripcion=m.descripcion,
        reglas=m.reglas,
    )


def _cliente(m: ClienteModel) -> Cliente:
    return Cliente(
        id=m.id, tenant_id=m.tenant_id, codigo_cliente=m.codigo_cliente, tipo=m.tipo,
        nombre=m.nombre, apellido=m.apellido, razon_social=m.razon_social, email=m.email,
        telefono=m.telefono, whatsapp=m.whatsapp, nit_ci=m.nit_ci, profesion=m.profesion,
        titulo=m.titulo, activo=m.activo, notas=m.notas, origen=m.origen,
        cuenta_cliente_id=m.cuenta_cliente_id, creado_en=m.creado_en,
    )


class ClienteRepositorySQLAlchemy(SQLAlchemyRepository, ClienteRepository):
    def _scope(self, stmt):  # noqa: ANN001
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteModel.tenant_id == self._tenant_id)
        return stmt

    async def add(self, cliente: Cliente) -> None:
        self._session.add(ClienteModel(
            id=cliente.id, tenant_id=cliente.tenant_id,
            codigo_cliente=cliente.codigo_cliente, tipo=cliente.tipo, nombre=cliente.nombre,
            apellido=cliente.apellido, razon_social=cliente.razon_social,
            email=cliente.email, telefono=cliente.telefono, whatsapp=cliente.whatsapp,
            nit_ci=cliente.nit_ci, profesion=cliente.profesion, titulo=cliente.titulo,
            activo=cliente.activo, notas=cliente.notas, origen=cliente.origen,
            cuenta_cliente_id=cliente.cuenta_cliente_id,
        ))
        await self._session.flush()

    async def get_by_id(self, cliente_id: UUID) -> Cliente | None:
        stmt = self._scope(select(ClienteModel).where(ClienteModel.id == cliente_id))
        m = (await self._session.execute(stmt)).scalar_one_or_none()
        return _cliente(m) if m is not None else None

    async def get_by_email(self, email: str) -> Cliente | None:
        stmt = self._scope(select(ClienteModel).where(ClienteModel.email == email))
        m = (await self._session.execute(stmt)).scalars().first()
        return _cliente(m) if m is not None else None

    async def get_by_cuenta(self, cuenta_cliente_id: UUID) -> Cliente | None:
        stmt = self._scope(
            select(ClienteModel).where(
                ClienteModel.cuenta_cliente_id == cuenta_cliente_id
            )
        )
        m = (await self._session.execute(stmt)).scalars().first()
        return _cliente(m) if m is not None else None

    async def update(self, cliente: Cliente) -> None:
        await self._session.merge(ClienteModel(
            id=cliente.id, tenant_id=cliente.tenant_id,
            codigo_cliente=cliente.codigo_cliente, tipo=cliente.tipo, nombre=cliente.nombre,
            apellido=cliente.apellido, razon_social=cliente.razon_social,
            email=cliente.email, telefono=cliente.telefono, whatsapp=cliente.whatsapp,
            nit_ci=cliente.nit_ci, profesion=cliente.profesion, titulo=cliente.titulo,
            activo=cliente.activo, notas=cliente.notas, origen=cliente.origen,
            cuenta_cliente_id=cliente.cuenta_cliente_id, creado_en=cliente.creado_en,
        ))
        await self._session.flush()

    async def listar(self, filtros: FiltrosCliente) -> list[Cliente]:
        stmt = self._scope(select(ClienteModel))
        if filtros.tipo is not None:
            stmt = stmt.where(ClienteModel.tipo == filtros.tipo)
        if filtros.origen is not None:
            stmt = stmt.where(ClienteModel.origen == filtros.origen)
        if filtros.busqueda:
            like = f"%{filtros.busqueda}%"
            stmt = stmt.where(
                or_(
                    ClienteModel.nombre.ilike(like),
                    ClienteModel.codigo_cliente.ilike(like),
                    ClienteModel.email.ilike(like),
                )
            )
        stmt = stmt.order_by(ClienteModel.creado_en.desc()).limit(filtros.limit).offset(
            filtros.offset
        )
        return [_cliente(m) for m in (await self._session.execute(stmt)).scalars()]

    async def proximo_codigo_num(self) -> int:
        stmt = self._scope(select(ClienteModel.codigo_cliente))
        codigos = (await self._session.execute(stmt)).scalars().all()
        maximo = 0
        for codigo in codigos:
            digitos = "".join(ch for ch in codigo if ch.isdigit())
            if digitos:
                maximo = max(maximo, int(digitos))
        return maximo + 1

    # ── direcciones ──
    async def add_direccion(self, direccion: ClienteDireccion) -> None:
        self._session.add(ClienteDireccionModel(
            id=direccion.id, tenant_id=direccion.tenant_id, cliente_id=direccion.cliente_id,
            nombre=direccion.nombre, direccion_completa=direccion.direccion_completa,
            ciudad=direccion.ciudad, es_principal=direccion.es_principal,
        ))
        await self._session.flush()

    async def get_direccion(self, direccion_id):  # noqa: ANN001, ANN201
        m = await self._session.get(ClienteDireccionModel, direccion_id)
        return _direccion(m) if m is not None else None

    async def list_direcciones(self, cliente_id):  # noqa: ANN001, ANN201
        stmt = select(ClienteDireccionModel).where(
            ClienteDireccionModel.cliente_id == cliente_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteDireccionModel.tenant_id == self._tenant_id)
        return [_direccion(m) for m in (await self._session.execute(stmt)).scalars()]

    async def update_direccion(self, direccion: ClienteDireccion) -> None:
        await self._session.merge(ClienteDireccionModel(
            id=direccion.id, tenant_id=direccion.tenant_id, cliente_id=direccion.cliente_id,
            nombre=direccion.nombre, direccion_completa=direccion.direccion_completa,
            ciudad=direccion.ciudad, es_principal=direccion.es_principal,
        ))
        await self._session.flush()

    async def delete_direccion(self, direccion_id) -> None:  # noqa: ANN001
        stmt = delete(ClienteDireccionModel).where(
            ClienteDireccionModel.id == direccion_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteDireccionModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt)

    async def clear_direccion_principal(self, cliente_id) -> None:  # noqa: ANN001
        stmt = update(ClienteDireccionModel).where(
            ClienteDireccionModel.cliente_id == cliente_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteDireccionModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt.values(es_principal=False))

    # ── contactos ──
    async def add_contacto(self, contacto: ClienteContacto) -> None:
        self._session.add(ClienteContactoModel(
            id=contacto.id, tenant_id=contacto.tenant_id, cliente_id=contacto.cliente_id,
            nombre=contacto.nombre, cargo=contacto.cargo, email=contacto.email,
            telefono=contacto.telefono, es_principal=contacto.es_principal,
        ))
        await self._session.flush()

    async def get_contacto(self, contacto_id):  # noqa: ANN001, ANN201
        m = await self._session.get(ClienteContactoModel, contacto_id)
        return _contacto(m) if m is not None else None

    async def list_contactos(self, cliente_id):  # noqa: ANN001, ANN201
        stmt = select(ClienteContactoModel).where(
            ClienteContactoModel.cliente_id == cliente_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteContactoModel.tenant_id == self._tenant_id)
        return [_contacto(m) for m in (await self._session.execute(stmt)).scalars()]

    async def delete_contacto(self, contacto_id) -> None:  # noqa: ANN001
        stmt = delete(ClienteContactoModel).where(
            ClienteContactoModel.id == contacto_id
        )
        if self._tenant_id is not None:
            stmt = stmt.where(ClienteContactoModel.tenant_id == self._tenant_id)
        await self._session.execute(stmt)


class SegmentoRepositorySQLAlchemy(SQLAlchemyRepository, SegmentoRepository):
    async def add(self, segmento: Segmento) -> None:
        self._session.add(SegmentoModel(
            id=segmento.id, tenant_id=segmento.tenant_id, nombre=segmento.nombre,
            descripcion=segmento.descripcion, reglas=segmento.reglas,
        ))
        await self._session.flush()

    async def get_by_id(self, segmento_id):  # noqa: ANN001, ANN201
        m = await self._session.get(SegmentoModel, segmento_id)
        return _segmento(m) if m is not None else None

    async def listar(self):  # noqa: ANN201
        stmt = select(SegmentoModel)
        if self._tenant_id is not None:
            stmt = stmt.where(SegmentoModel.tenant_id == self._tenant_id)
        return [_segmento(m) for m in (await self._session.execute(stmt)).scalars()]

    async def asignar_cliente(
        self, segmento_id, cliente_id, manual: bool = True
    ) -> None:  # noqa: ANN001
        self._session.add(ClienteSegmentoModel(
            tenant_id=self._tenant_id, cliente_id=cliente_id, segmento_id=segmento_id,
            asignado_manualmente=manual,
        ))
        await self._session.flush()

    async def list_por_cliente(self, cliente_id):  # noqa: ANN001, ANN201
        stmt = (
            select(SegmentoModel)
            .join(ClienteSegmentoModel, ClienteSegmentoModel.segmento_id == SegmentoModel.id)
            .where(ClienteSegmentoModel.cliente_id == cliente_id)
        )
        if self._tenant_id is not None:
            stmt = stmt.where(SegmentoModel.tenant_id == self._tenant_id)
        return [_segmento(m) for m in (await self._session.execute(stmt)).scalars()]
