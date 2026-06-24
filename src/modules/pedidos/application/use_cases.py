"""Use cases del módulo pedidos (capa application).

Incluye la operación crítica ConfirmarVenta (Unit of Work) y la Factory CrearPedido.
Todos dependen de ports (PedidoUnitOfWork, PrecioResolver, InventarioService).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from src.modules.crm.domain.entities import Cliente
from src.modules.inventario.application.services import InventarioService
from src.modules.pedidos.application.dtos import (
    ItemPedidoInput,
    PedidoDetalleDTO,
    PedidoDTO,
)
from src.modules.pedidos.application.unit_of_work import PedidoUnitOfWork
from src.modules.pedidos.domain.entities import (
    CANALES,
    ESTADOS_CANCELABLES,
    Pedido,
    PedidoEstadoHistorial,
    PedidoItem,
    PedidoYaConfirmadoError,
    TransicionInvalidaError,
)
from src.modules.pedidos.domain.ports import FiltrosPedido
from src.modules.pedidos.domain.whatsapp_builder import WhatsAppMensajeBuilder
from src.shared.domain.exceptions import NotFoundError, ValidationError
from src.shared.domain.ports.precio_strategy import PrecioResolver


async def _registrar_historial(
    uow: PedidoUnitOfWork,
    pedido: Pedido,
    *,
    anterior: str | None,
    nuevo: str,
    usuario: UUID | None,
    notas: str | None = None,
) -> None:
    await uow.pedidos.add_historial(PedidoEstadoHistorial(
        tenant_id=pedido.tenant_id, pedido_id=pedido.id, estado_anterior=anterior,
        estado_nuevo=nuevo, usuario_id=usuario, notas=notas,
    ))


async def _construir_pedido(
    uow: PedidoUnitOfWork,
    resolver: PrecioResolver,
    *,
    tenant_id: UUID,
    canal: str,
    estado: str,
    cliente: Cliente | None,
    items_input: Sequence[ItemPedidoInput],
    notas_cliente: str | None,
    usuario_vendedor_id: UUID | None,
    descuento_total: Decimal,
) -> Pedido:
    if canal not in CANALES:
        raise ValidationError(f"Canal inválido: {canal}")
    if not items_input:
        raise ValidationError("El pedido debe tener al menos un ítem.")

    tipo = cliente.tipo if cliente else "publico"
    cliente_id = cliente.id if cliente else None

    anio = datetime.now(timezone.utc).year
    correlativo = await uow.pedidos.proximo_numero(anio)
    numero = f"PED-{anio}-{correlativo:05d}"

    lista_id: UUID | None = None
    if cliente_id is not None and tipo == "profesional":
        lista_id = await uow.precios.get_lista_asignada(cliente_id)
    if lista_id is None:
        default = await uow.precios.get_default_lista()
        lista_id = default.id if default else None

    pedido = Pedido(
        tenant_id=tenant_id, numero_pedido=numero, canal=canal, estado=estado,
        cliente_id=cliente_id, lista_precios_id=lista_id, moneda="BOB",
        notas_cliente=notas_cliente, usuario_vendedor_id=usuario_vendedor_id,
        descuento_total=descuento_total,
    )
    await uow.pedidos.add(pedido)

    for inp in items_input:
        if inp.cantidad <= 0:
            raise ValidationError("La cantidad de cada ítem debe ser positiva.")
        producto = await uow.productos.get_by_id(inp.producto_id)
        if producto is None:
            raise NotFoundError(f"Producto {inp.producto_id} no encontrado.")
        precio = await resolver.precio_para(
            producto_id=inp.producto_id, variante_id=inp.variante_id,
            tipo_cliente=tipo, cliente_id=cliente_id,
        )
        if precio is None:
            raise ValidationError(
                f"El producto '{producto.nombre}' no tiene precio configurado."
            )
        item = PedidoItem(
            tenant_id=tenant_id, pedido_id=pedido.id, producto_id=inp.producto_id,
            variante_id=inp.variante_id, nombre_snapshot=producto.nombre,
            precio_snapshot=precio, cantidad=inp.cantidad, descuento=inp.descuento,
        )
        item.calcular_subtotal()
        pedido.items.append(item)
        await uow.pedidos.add_item(item)

    pedido.recalcular_totales()
    await uow.pedidos.update(pedido)
    return pedido


class CrearPedidoUseCase:
    """Factory: valida stock (reserva), aplica precios (Strategy), genera número."""

    def __init__(
        self, uow: PedidoUnitOfWork, resolver: PrecioResolver, inventario: InventarioService
    ) -> None:
        self._uow = uow
        self._resolver = resolver
        self._service = inventario

    async def execute(
        self,
        *,
        tenant_id: UUID,
        canal: str,
        items: Sequence[ItemPedidoInput],
        cliente_id: UUID | None = None,
        notas_cliente: str | None = None,
        usuario_vendedor_id: UUID | None = None,
        descuento_total: Decimal = Decimal("0"),
    ) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cliente = await uow.clientes.get_by_id(cliente_id) if cliente_id else None
            almacen = await uow.almacenes.get_principal()
            if almacen is None:
                raise NotFoundError("No hay un almacén configurado para el tenant.")

            pedido = await _construir_pedido(
                uow, self._resolver, tenant_id=tenant_id, canal=canal, estado="nuevo",
                cliente=cliente, items_input=items, notas_cliente=notas_cliente,
                usuario_vendedor_id=usuario_vendedor_id, descuento_total=descuento_total,
            )
            for item in pedido.items:
                await self._service.reservar(
                    uow, tenant_id=tenant_id, producto_id=item.producto_id,
                    variante_id=item.variante_id, almacen_id=almacen.id,
                    cantidad=item.cantidad, referencia_id=pedido.id,
                )
            await _registrar_historial(
                uow, pedido, anterior=None, nuevo="nuevo", usuario=usuario_vendedor_id
            )
            await uow.commit()
            return PedidoDetalleDTO.from_entity(pedido)


class ConfirmarVentaUseCase:
    """Operación crítica (Unit of Work): confirma estado + descuenta stock +
    registra movimiento + historial, todo atómico. Rollback total si algo falla."""

    def __init__(self, uow: PedidoUnitOfWork, inventario: InventarioService) -> None:
        self._uow = uow
        self._service = inventario

    async def execute(
        self, *, tenant_id: UUID, pedido_id: UUID, usuario_id: UUID | None = None
    ) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedido = await uow.pedidos.get_by_id(pedido_id)
            if pedido is None:
                raise NotFoundError("Pedido no encontrado.")
            if pedido.estado == "confirmado":
                raise PedidoYaConfirmadoError("El pedido ya fue confirmado.")

            anterior = pedido.cambiar_estado("confirmado")  # valida la transición
            items = await uow.pedidos.list_items(pedido_id)
            almacen = await uow.almacenes.get_principal()
            if almacen is None:
                raise NotFoundError("No hay un almacén configurado para el tenant.")

            for item in items:
                await self._service.confirmar_salida(
                    uow, tenant_id=tenant_id, producto_id=item.producto_id,
                    variante_id=item.variante_id, almacen_id=almacen.id,
                    cantidad=item.cantidad, usuario_id=usuario_id,
                    referencia_id=pedido.id,
                )
            await uow.pedidos.update(pedido)
            await _registrar_historial(
                uow, pedido, anterior=anterior, nuevo="confirmado", usuario=usuario_id
            )
            await uow.commit()
            pedido.items = items
            return PedidoDetalleDTO.from_entity(pedido)


class CancelarPedidoUseCase:
    """Unit of Work: cancela + libera reservas + historial."""

    def __init__(self, uow: PedidoUnitOfWork, inventario: InventarioService) -> None:
        self._uow = uow
        self._service = inventario

    async def execute(
        self,
        *,
        tenant_id: UUID,
        pedido_id: UUID,
        usuario_id: UUID | None = None,
        motivo: str | None = None,
    ) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedido = await uow.pedidos.get_by_id(pedido_id)
            if pedido is None:
                raise NotFoundError("Pedido no encontrado.")
            if pedido.estado not in ESTADOS_CANCELABLES:
                raise TransicionInvalidaError(
                    f"No se puede cancelar un pedido en estado '{pedido.estado}'."
                )
            anterior = pedido.cambiar_estado("cancelado")
            items = await uow.pedidos.list_items(pedido_id)
            almacen = await uow.almacenes.get_principal()
            if almacen is not None:
                for item in items:
                    await self._service.liberar(
                        uow, tenant_id=tenant_id, producto_id=item.producto_id,
                        variante_id=item.variante_id, almacen_id=almacen.id,
                        cantidad=item.cantidad, referencia_id=pedido.id,
                    )
            await uow.pedidos.update(pedido)
            await _registrar_historial(
                uow, pedido, anterior=anterior, nuevo="cancelado",
                usuario=usuario_id, notas=motivo,
            )
            await uow.commit()
            pedido.items = items
            return PedidoDetalleDTO.from_entity(pedido)


class CambiarEstadoPedidoUseCase:
    def __init__(self, uow: PedidoUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        pedido_id: UUID,
        nuevo_estado: str,
        usuario_id: UUID | None = None,
        notas: str | None = None,
    ) -> PedidoDetalleDTO:
        if nuevo_estado in {"confirmado", "cancelado"}:
            raise ValidationError(
                "Usá los endpoints de confirmar/cancelar para esos estados."
            )
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedido = await uow.pedidos.get_by_id(pedido_id)
            if pedido is None:
                raise NotFoundError("Pedido no encontrado.")
            anterior = pedido.cambiar_estado(nuevo_estado)
            await uow.pedidos.update(pedido)
            await _registrar_historial(
                uow, pedido, anterior=anterior, nuevo=nuevo_estado,
                usuario=usuario_id, notas=notas,
            )
            pedido.items = await uow.pedidos.list_items(pedido_id)
            await uow.commit()
            return PedidoDetalleDTO.from_entity(pedido)


class RegistrarVentaPresencialUseCase:
    """Crea un pedido canal=presencial directamente en 'confirmado' (descuenta stock)."""

    def __init__(
        self, uow: PedidoUnitOfWork, resolver: PrecioResolver, inventario: InventarioService
    ) -> None:
        self._uow = uow
        self._resolver = resolver
        self._service = inventario

    async def execute(
        self,
        *,
        tenant_id: UUID,
        items: Sequence[ItemPedidoInput],
        cliente_id: UUID | None = None,
        usuario_vendedor_id: UUID | None = None,
        notas_cliente: str | None = None,
        descuento_total: Decimal = Decimal("0"),
    ) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cliente = await uow.clientes.get_by_id(cliente_id) if cliente_id else None
            almacen = await uow.almacenes.get_principal()
            if almacen is None:
                raise NotFoundError("No hay un almacén configurado para el tenant.")

            pedido = await _construir_pedido(
                uow, self._resolver, tenant_id=tenant_id, canal="presencial",
                estado="confirmado", cliente=cliente, items_input=items,
                notas_cliente=notas_cliente, usuario_vendedor_id=usuario_vendedor_id,
                descuento_total=descuento_total,
            )
            for item in pedido.items:
                await self._service.confirmar_salida(
                    uow, tenant_id=tenant_id, producto_id=item.producto_id,
                    variante_id=item.variante_id, almacen_id=almacen.id,
                    cantidad=item.cantidad, usuario_id=usuario_vendedor_id,
                    referencia_id=pedido.id,
                )
            await _registrar_historial(
                uow, pedido, anterior=None, nuevo="confirmado",
                usuario=usuario_vendedor_id,
            )
            await uow.commit()
            return PedidoDetalleDTO.from_entity(pedido)


class ObtenerPedidoUseCase:
    def __init__(self, uow: PedidoUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, pedido_id: UUID) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedido = await uow.pedidos.get_by_id(pedido_id)
            if pedido is None:
                raise NotFoundError("Pedido no encontrado.")
            pedido.items = await uow.pedidos.list_items(pedido_id)
            return PedidoDetalleDTO.from_entity(pedido)


class ListarPedidosUseCase:
    def __init__(self, uow: PedidoUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        canal: str | None = None,
        estado: str | None = None,
        cliente_id: UUID | None = None,
    ) -> list[PedidoDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedidos = await uow.pedidos.listar(
                FiltrosPedido(canal=canal, estado=estado, cliente_id=cliente_id)
            )
            return [PedidoDTO.from_entity(p) for p in pedidos]


class GenerarMensajeWhatsAppUseCase:
    def __init__(self, uow: PedidoUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, pedido_id: UUID) -> str:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            pedido = await uow.pedidos.get_by_id(pedido_id)
            if pedido is None:
                raise NotFoundError("Pedido no encontrado.")
            pedido.items = await uow.pedidos.list_items(pedido_id)
            numero = await uow.pedidos.get_whatsapp_numero()
            if not numero:
                raise ValidationError(
                    "El tenant no tiene número de WhatsApp configurado."
                )
            cliente = (
                await uow.clientes.get_by_id(pedido.cliente_id)
                if pedido.cliente_id
                else None
            )
            tenant = await uow.tenants.get_by_id(tenant_id)
            tienda = tenant.nombre if tenant else "Pedido"
            nombre = cliente.nombre_completo if cliente else "Cliente"
            tipo = cliente.tipo if cliente else "publico"

            builder = (
                WhatsAppMensajeBuilder()
                .con_tienda(tienda)
                .con_cliente(nombre, tipo)
                .con_pedido(pedido)
            )
            return builder.construir_url(numero)


class ReOrdenarUseCase:
    """Crea un pedido nuevo con los mismos ítems de uno anterior (valida stock)."""

    def __init__(
        self, uow: PedidoUnitOfWork, resolver: PrecioResolver, inventario: InventarioService
    ) -> None:
        self._uow = uow
        self._resolver = resolver
        self._service = inventario

    async def execute(
        self,
        *,
        tenant_id: UUID,
        pedido_id: UUID,
        usuario_vendedor_id: UUID | None = None,
    ) -> PedidoDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            original = await uow.pedidos.get_by_id(pedido_id)
            if original is None:
                raise NotFoundError("Pedido original no encontrado.")
            items_originales = await uow.pedidos.list_items(pedido_id)
            if not items_originales:
                raise ValidationError("El pedido original no tiene ítems.")
            items_input = [
                ItemPedidoInput(
                    producto_id=i.producto_id, cantidad=i.cantidad,
                    variante_id=i.variante_id,
                )
                for i in items_originales
            ]
            cliente = (
                await uow.clientes.get_by_id(original.cliente_id)
                if original.cliente_id
                else None
            )
            almacen = await uow.almacenes.get_principal()
            if almacen is None:
                raise NotFoundError("No hay un almacén configurado para el tenant.")

            pedido = await _construir_pedido(
                uow, self._resolver, tenant_id=tenant_id, canal=original.canal,
                estado="nuevo", cliente=cliente, items_input=items_input,
                notas_cliente=None, usuario_vendedor_id=usuario_vendedor_id,
                descuento_total=Decimal("0"),
            )
            for item in pedido.items:
                await self._service.reservar(
                    uow, tenant_id=tenant_id, producto_id=item.producto_id,
                    variante_id=item.variante_id, almacen_id=almacen.id,
                    cantidad=item.cantidad, referencia_id=pedido.id,
                )
            await _registrar_historial(
                uow, pedido, anterior=None, nuevo="nuevo", usuario=usuario_vendedor_id
            )
            await uow.commit()
            return PedidoDetalleDTO.from_entity(pedido)
