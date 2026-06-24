"""Port: Strategy de precios (capa domain).

`PrecioStrategy` encapsula CÓMO se resuelve el precio de un producto/variante
(qué lista usar). `PrecioResolver` selecciona la estrategia según el tipo de
cliente. Las implementaciones concretas viven en `precios/infrastructure/`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from uuid import UUID


class PrecioStrategy(ABC):
    @abstractmethod
    async def obtener(
        self, producto_id: UUID, variante_id: UUID | None = None
    ) -> Decimal | None: ...


class PrecioResolver(ABC):
    @abstractmethod
    async def precio_para(
        self,
        *,
        producto_id: UUID,
        variante_id: UUID | None = None,
        tipo_cliente: str = "publico",
        cliente_id: UUID | None = None,
    ) -> Decimal | None: ...
