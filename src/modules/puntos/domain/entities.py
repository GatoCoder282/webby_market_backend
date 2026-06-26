"""Entidades del programa de puntos (capa domain, pura).

Parte 3 / Bloque D: SOLO estructura (campos). La lógica de acumulación/canje y la
automatización de cliente_fiel (vía `reglas_fidelidad`) se implementan en una
iteración futura; las tablas ya existen (migración 0005) para no migrar de nuevo.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from src.shared.domain.entity import Entity


@dataclass(eq=False, kw_only=True)
class PuntosConfig(Entity):
    tenant_id: UUID
    puntos_por_boliviano: Decimal = Decimal("0.1")
    valor_punto_en_bolivianos: Decimal = Decimal("0.1")
    reglas_fidelidad: dict | None = None  # umbral de compras → cliente_fiel (futuro)
    activo: bool = False


@dataclass(eq=False, kw_only=True)
class PuntosCliente(Entity):
    tenant_id: UUID
    cliente_id: UUID
    saldo_actual: int = 0


@dataclass(eq=False, kw_only=True)
class PuntosMovimiento(Entity):
    tenant_id: UUID
    cliente_id: UUID
    tipo: str  # ganancia | canje | expiracion | ajuste
    puntos: int
    referencia_tipo: str | None = None
    referencia_id: UUID | None = None
    descripcion: str | None = None
    creado_en: datetime | None = None
