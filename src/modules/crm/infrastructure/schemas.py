"""Schemas Pydantic del módulo CRM (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CrearClienteRequest(BaseModel):
    nombre: NonEmptyStr
    tipo: str = "publico"
    apellido: str | None = None
    razon_social: str | None = None
    email: str | None = None
    telefono: str | None = None
    whatsapp: str | None = None
    nit_ci: str | None = None
    profesion: str | None = None
    titulo: str | None = None
    origen: str = "presencial"


class ClienteResponse(BaseModel):
    id: UUID
    codigo_cliente: str
    tipo: str
    nombre: str
    apellido: str | None
    razon_social: str | None
    email: str | None
    telefono: str | None
    activo: bool


class ClienteDetalleResponse(BaseModel):
    """Detalle completo + estado de precio profesional (`lista_precios_id`)."""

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


class AsignarListaRequest(BaseModel):
    lista_id: UUID


class EditarClienteRequest(BaseModel):
    nombre: str | None = None
    apellido: str | None = None
    telefono: str | None = None
    whatsapp: str | None = None
    tipo: str | None = None
    notas: str | None = None


class DireccionRequest(BaseModel):
    direccion_completa: NonEmptyStr
    nombre: str | None = None
    ciudad: str | None = None
    es_principal: bool = False


class EditarDireccionRequest(BaseModel):
    direccion_completa: str | None = None
    nombre: str | None = None
    ciudad: str | None = None
    es_principal: bool | None = None


class DireccionResponse(BaseModel):
    id: UUID
    nombre: str | None
    direccion_completa: str
    ciudad: str | None
    es_principal: bool


class ContactoRequest(BaseModel):
    nombre: NonEmptyStr
    cargo: str | None = None
    email: str | None = None
    telefono: str | None = None
    es_principal: bool = False


class ContactoResponse(BaseModel):
    id: UUID
    nombre: str
    cargo: str | None
    email: str | None
    telefono: str | None
    es_principal: bool


class SegmentoRequest(BaseModel):
    nombre: NonEmptyStr
    descripcion: str | None = None


class SegmentoResponse(BaseModel):
    id: UUID
    nombre: str
    descripcion: str | None


class AsignarSegmentoRequest(BaseModel):
    cliente_id: UUID


class ImportResultResponse(BaseModel):
    creados: int
    actualizados: int
    fallidos: list[dict]
