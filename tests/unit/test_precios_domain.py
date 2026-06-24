"""Tests unitarios de precios: Strategy Pattern (sin DB)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.modules.precios.infrastructure.strategies import (
    PrecioProfesionalStrategy,
    PrecioPublicoStrategy,
)


class FakePreciosRepo:
    def __init__(self, default: ListaDePrecios | None, precios: dict) -> None:
        self._default = default
        self._precios = precios  # {(lista_id, producto_id, variante_id): Decimal}
        self._asignaciones: dict[UUID, UUID] = {}

    async def get_default_lista(self) -> ListaDePrecios | None:
        return self._default

    async def get_precio(self, lista_id, producto_id, variante_id):  # noqa: ANN001
        valor = self._precios.get((lista_id, producto_id, variante_id))
        if valor is None:
            return None
        return Precio(
            tenant_id=uuid4(), producto_id=producto_id, lista_precios_id=lista_id,
            precio=valor, variante_id=variante_id,
        )

    async def get_lista_asignada(self, cliente_id):  # noqa: ANN001
        return self._asignaciones.get(cliente_id)


async def test_precio_publico_usa_lista_default() -> None:
    pid = uuid4()
    default = ListaDePrecios(tenant_id=uuid4(), nombre="Público", es_default=True)
    repo = FakePreciosRepo(default, {(default.id, pid, None): Decimal("100")})
    assert await PrecioPublicoStrategy(repo).obtener(pid) == Decimal("100")


async def test_precio_profesional_usa_su_lista() -> None:
    pid = uuid4()
    default = ListaDePrecios(tenant_id=uuid4(), nombre="Público", es_default=True)
    prof = ListaDePrecios(tenant_id=uuid4(), nombre="Profesional")
    repo = FakePreciosRepo(
        default,
        {(default.id, pid, None): Decimal("100"), (prof.id, pid, None): Decimal("80")},
    )
    assert await PrecioProfesionalStrategy(repo, prof.id).obtener(pid) == Decimal("80")


async def test_precio_profesional_cae_a_default_si_no_tiene() -> None:
    pid = uuid4()
    default = ListaDePrecios(tenant_id=uuid4(), nombre="Público", es_default=True)
    prof = ListaDePrecios(tenant_id=uuid4(), nombre="Profesional")
    repo = FakePreciosRepo(default, {(default.id, pid, None): Decimal("100")})
    assert await PrecioProfesionalStrategy(repo, prof.id).obtener(pid) == Decimal("100")


def test_precio_expirado_no_vigente() -> None:
    ahora = datetime.now(timezone.utc)
    precio = Precio(
        tenant_id=uuid4(), producto_id=uuid4(), lista_precios_id=uuid4(),
        precio=Decimal("10"), valido_hasta=ahora - timedelta(days=1),
    )
    assert precio.vigente(ahora) is False
