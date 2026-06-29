"""DTOs del módulo CRM (capa application)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from dataclasses import field

from src.modules.crm.domain.entities import (
    Cliente,
    ClienteContacto,
    ClienteDireccion,
    Segmento,
)


@dataclass(frozen=True)
class ClienteDTO:
    id: UUID
    codigo_cliente: str
    tipo: str
    nombre: str
    apellido: str | None
    razon_social: str | None
    email: str | None
    telefono: str | None
    activo: bool

    @classmethod
    def from_entity(cls, c: Cliente) -> "ClienteDTO":
        return cls(
            id=c.id, codigo_cliente=c.codigo_cliente, tipo=c.tipo, nombre=c.nombre,
            apellido=c.apellido, razon_social=c.razon_social, email=c.email,
            telefono=c.telefono, activo=c.activo,
        )


@dataclass(frozen=True)
class ClienteDetalleDTO:
    """Detalle completo del cliente + estado de precio profesional (lista asignada)."""

    id: UUID
    codigo_cliente: str
    tipo: str
    nombre: str
    apellido: str | None
    razon_social: str | None
    email: str | None
    telefono: str | None
    whatsapp: str | None
    nit_ci: str | None
    profesion: str | None
    titulo: str | None
    notas: str | None
    origen: str | None
    activo: bool
    creado_en: datetime | None
    lista_precios_id: UUID | None

    @classmethod
    def from_entity(
        cls, c: Cliente, lista_precios_id: UUID | None
    ) -> "ClienteDetalleDTO":
        return cls(
            id=c.id, codigo_cliente=c.codigo_cliente, tipo=c.tipo, nombre=c.nombre,
            apellido=c.apellido, razon_social=c.razon_social, email=c.email,
            telefono=c.telefono, whatsapp=c.whatsapp, nit_ci=c.nit_ci,
            profesion=c.profesion, titulo=c.titulo, notas=c.notas, origen=c.origen,
            activo=c.activo, creado_en=c.creado_en, lista_precios_id=lista_precios_id,
        )


@dataclass(frozen=True)
class DireccionDTO:
    id: UUID
    nombre: str | None
    direccion_completa: str
    ciudad: str | None
    es_principal: bool

    @classmethod
    def from_entity(cls, d: ClienteDireccion) -> "DireccionDTO":
        return cls(
            id=d.id, nombre=d.nombre, direccion_completa=d.direccion_completa,
            ciudad=d.ciudad, es_principal=d.es_principal,
        )


@dataclass(frozen=True)
class ContactoDTO:
    id: UUID
    nombre: str
    cargo: str | None
    email: str | None
    telefono: str | None
    es_principal: bool

    @classmethod
    def from_entity(cls, c: ClienteContacto) -> "ContactoDTO":
        return cls(
            id=c.id, nombre=c.nombre, cargo=c.cargo, email=c.email,
            telefono=c.telefono, es_principal=c.es_principal,
        )


@dataclass(frozen=True)
class SegmentoDTO:
    id: UUID
    nombre: str
    descripcion: str | None

    @classmethod
    def from_entity(cls, s: Segmento) -> "SegmentoDTO":
        return cls(id=s.id, nombre=s.nombre, descripcion=s.descripcion)


@dataclass(frozen=True)
class ImportResultDTO:
    creados: int
    actualizados: int
    fallidos: list[dict] = field(default_factory=list)
