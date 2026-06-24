"""Schemas Pydantic del módulo inventario (capa infrastructure)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AjusteStockRequest(BaseModel):
    cantidad: int  # delta: positivo o negativo
    motivo: NonEmptyStr
    variante_id: UUID | None = None


class EntradaStockRequest(BaseModel):
    cantidad: int
    motivo: str | None = None
    variante_id: UUID | None = None


class InventarioResponse(BaseModel):
    producto_id: UUID
    variante_id: UUID | None
    almacen_id: UUID
    stock_actual: int
    stock_reservado: int
    disponible: int
    stock_minimo: int


class MovimientoResponse(BaseModel):
    id: UUID
    producto_id: UUID
    variante_id: UUID | None
    tipo: str
    cantidad: int
    stock_anterior: int
    stock_nuevo: int
    motivo: str | None
    referencia_tipo: str | None
    creado_en: datetime | None
