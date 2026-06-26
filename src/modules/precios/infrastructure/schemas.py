"""Schemas Pydantic del módulo precios (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class CrearListaRequest(BaseModel):
    nombre: NonEmptyStr
    es_default: bool = False
    # publico | profesional | None. Identifica a qué tipo de cliente apunta la lista
    # (no activa precios por sí solo; la asignación al cliente sigue siendo manual).
    tipo_cliente: str | None = None
    moneda: str = "BOB"


class EditarListaRequest(BaseModel):
    nombre: str | None = None
    es_default: bool | None = None
    tipo_cliente: str | None = None
    activa: bool | None = None


class ListaResponse(BaseModel):
    id: UUID
    nombre: str
    es_default: bool
    tipo_cliente: str | None
    moneda: str
    activa: bool


class SetPrecioRequest(BaseModel):
    lista_precios_id: UUID
    precio: Decimal
    variante_id: UUID | None = None
    precio_comparacion: Decimal | None = None
    valido_desde: datetime | None = None
    valido_hasta: datetime | None = None


class PrecioResponse(BaseModel):
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    lista_precios_id: UUID
    precio: Decimal
    precio_comparacion: Decimal | None
    activo: bool
