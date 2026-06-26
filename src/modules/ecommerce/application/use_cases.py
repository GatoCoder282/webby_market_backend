"""Use cases del módulo ecommerce (capa application).

Tres grupos:
- CuentaWebUseCases: registro/login/verificación/reset/perfil de la cuenta GLOBAL.
- CarritoUseCases: operaciones del carrito (por tienda).
- CheckoutUseCase: convierte el carrito en pedido (reusa CrearPedido) + notifica.

Las operaciones sobre la cuenta global NO fijan tenant (la tabla es global, sin RLS).
Las del carrito / perfil / checkout sí fijan tenant (RLS).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from src.modules.crm.domain.entities import Cliente, formatear_codigo_cliente
from src.modules.ecommerce.application.dtos import (
    CarritoDTO,
    CuentaWebDTO,
    TokensWebDTO,
)
from src.modules.ecommerce.application.unit_of_work import EcommerceUnitOfWork
from src.modules.ecommerce.domain.entities import (
    TIPOS_DECLARADOS,
    Carrito,
    CuentaClienteWeb,
    TokenCuentaWeb,
)
from src.modules.inventario.domain.entities import StockInsuficienteError
from src.modules.pedidos.application.dtos import ItemPedidoInput, PedidoDetalleDTO
from src.modules.pedidos.application.use_cases import (
    CrearPedidoUseCase,
    GenerarMensajeWhatsAppUseCase,
)
from src.modules.usuarios.domain.value_objects import Email, Password
from src.shared.application.ports.email_sender import EmailSender
from src.shared.application.ports.password_hasher import PasswordHasher
from src.shared.application.ports.token_service import TokenService
from src.shared.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger("webby.ecommerce")

_VERIF_HORAS = 24
_RESET_HORAS = 2
_CREDENCIALES = "Email o contraseña incorrectos."


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


async def ensure_cliente_para_cuenta(
    uow: EcommerceUnitOfWork, cuenta: CuentaClienteWeb, tenant_id: UUID
) -> Cliente:
    """Crea (o devuelve) el Cliente del tenant vinculado a la cuenta global.

    El tipo del Cliente refleja lo declarado por el cliente; el precio profesional
    NO se activa acá (sigue siendo manual: el admin asigna la lista). Requiere
    tenant fijado.
    """
    cliente = await uow.clientes.get_by_cuenta(cuenta.id)
    if cliente is not None:
        return cliente
    codigo = formatear_codigo_cliente(await uow.clientes.proximo_codigo_num())
    cliente = Cliente(
        tenant_id=tenant_id, codigo_cliente=codigo,
        nombre=cuenta.nombre or cuenta.email, email=cuenta.email,
        telefono=cuenta.telefono, tipo=cuenta.tipo_declarado or "publico",
        origen="web", cuenta_cliente_id=cuenta.id,
    )
    await uow.clientes.add(cliente)
    return cliente


class CuentaWebUseCases:
    def __init__(
        self,
        uow: EcommerceUnitOfWork,
        hasher: PasswordHasher,
        tokens: TokenService,
        email_sender: EmailSender,
        frontend_url: str,
    ) -> None:
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens
        self._email = email_sender
        self._frontend = frontend_url.rstrip("/")

    # ─── registro ───
    async def registrar(
        self,
        *,
        email: str,
        password: str,
        nombre: str | None = None,
        telefono: str | None = None,
        tipo_declarado: str = "publico",
        datos_profesionales: dict | None = None,
    ) -> CuentaWebDTO:
        email_norm = Email(email).value
        Password(password)
        if tipo_declarado not in TIPOS_DECLARADOS:
            raise ValidationError("tipo_declarado debe ser 'publico' o 'profesional'.")
        async with self._uow as uow:
            if await uow.cuentas_web.get_by_email(email_norm) is not None:
                raise ConflictError("Ya existe una cuenta con ese email.")
            cuenta = CuentaClienteWeb(
                email=email_norm, password_hash=self._hasher.hash(password),
                nombre=nombre, telefono=telefono, tipo_declarado=tipo_declarado,
                datos_profesionales=datos_profesionales,
            )
            await uow.cuentas_web.add(cuenta)
            raw = self._tokens.generate_refresh_token()
            await uow.tokens_cuenta_web.add(TokenCuentaWeb(
                cuenta_cliente_id=cuenta.id, proposito="verificacion",
                token_hash=self._tokens.hash_refresh_token(raw),
                expira_en=_ahora() + timedelta(hours=_VERIF_HORAS),
            ))
            await uow.commit()
            dto = CuentaWebDTO.from_entity(cuenta)
            destino = cuenta.email

        await self._enviar(
            destino, "Verificá tu email — WEBBY",
            f'<p>¡Gracias por registrarte!</p><p><a href="{self._frontend}'
            f'/verify-email?token={raw}">Verificar mi email</a></p>',
        )
        return dto

    async def login(self, *, email: str, password: str) -> tuple[TokensWebDTO, CuentaWebDTO]:
        async with self._uow as uow:
            try:
                email_norm = Email(email).value
            except ValidationError as exc:
                raise AuthenticationError(_CREDENCIALES) from exc
            cuenta = await uow.cuentas_web.get_by_email(email_norm)
            if (
                cuenta is None
                or not cuenta.activo
                or cuenta.password_hash is None
                or not self._hasher.verify(password, cuenta.password_hash)
            ):
                raise AuthenticationError(_CREDENCIALES)
            cuenta.ultimo_login = _ahora()
            await uow.cuentas_web.update(cuenta)
            await uow.commit()
            dto = CuentaWebDTO.from_entity(cuenta)
            cuenta_id = cuenta.id
        return self._emitir_tokens(cuenta_id), dto

    async def login_o_registro_google(
        self, *, email: str, nombre: str | None = None, oauth_id: str | None = None
    ) -> TokensWebDTO:
        """Login (o registro al vuelo) vía Google. La cuenta queda verificada porque
        Google ya validó el email."""
        email_norm = Email(email).value
        async with self._uow as uow:
            cuenta = await uow.cuentas_web.get_by_email(email_norm)
            if cuenta is None:
                cuenta = CuentaClienteWeb(
                    email=email_norm, nombre=nombre, verificado=True,
                    proveedor_oauth="google", oauth_id=oauth_id, tipo_declarado="publico",
                )
                await uow.cuentas_web.add(cuenta)
            else:
                if cuenta.proveedor_oauth is None:
                    cuenta.proveedor_oauth = "google"
                    cuenta.oauth_id = oauth_id
                cuenta.ultimo_login = _ahora()
                await uow.cuentas_web.update(cuenta)
            await uow.commit()
            cuenta_id = cuenta.id
        return self._emitir_tokens(cuenta_id)

    async def verificar_email(self, *, token: str) -> None:
        async with self._uow as uow:
            t = await uow.tokens_cuenta_web.get_by_hash(
                self._tokens.hash_refresh_token(token)
            )
            if t is None or not t.es_valido(_ahora(), "verificacion"):
                raise ValidationError("Token de verificación inválido o expirado.")
            cuenta = await uow.cuentas_web.get_by_id(t.cuenta_cliente_id)
            if cuenta is None:
                raise NotFoundError("Cuenta no encontrada.")
            cuenta.verificado = True
            await uow.cuentas_web.update(cuenta)
            await uow.tokens_cuenta_web.marcar_usado(t.id)
            await uow.commit()

    async def solicitar_reset(self, *, email: str) -> None:
        async with self._uow as uow:
            try:
                email_norm = Email(email).value
            except ValidationError:
                return
            cuenta = await uow.cuentas_web.get_by_email(email_norm)
            if cuenta is None or not cuenta.activo:
                return
            raw = self._tokens.generate_refresh_token()
            await uow.tokens_cuenta_web.add(TokenCuentaWeb(
                cuenta_cliente_id=cuenta.id, proposito="reset",
                token_hash=self._tokens.hash_refresh_token(raw),
                expira_en=_ahora() + timedelta(hours=_RESET_HORAS),
            ))
            await uow.commit()
            destino = cuenta.email
        await self._enviar(
            destino, "Restablecer contraseña — WEBBY",
            f'<p><a href="{self._frontend}/reset-password?token={raw}">'
            f"Restablecer mi contraseña</a> (expira en {_RESET_HORAS}h)</p>",
        )

    async def reset_password(self, *, token: str, password_nuevo: str) -> None:
        Password(password_nuevo)
        async with self._uow as uow:
            t = await uow.tokens_cuenta_web.get_by_hash(
                self._tokens.hash_refresh_token(token)
            )
            if t is None or not t.es_valido(_ahora(), "reset"):
                raise ValidationError("Token inválido o expirado.")
            cuenta = await uow.cuentas_web.get_by_id(t.cuenta_cliente_id)
            if cuenta is None:
                raise NotFoundError("Cuenta no encontrada.")
            cuenta.password_hash = self._hasher.hash(password_nuevo)
            await uow.cuentas_web.update(cuenta)
            await uow.tokens_cuenta_web.marcar_usado(t.id)
            await uow.commit()

    async def refresh(self, *, refresh_token: str) -> TokensWebDTO:
        cuenta_id = self._tokens.decode_cliente_web_refresh(refresh_token)
        async with self._uow as uow:
            cuenta = await uow.cuentas_web.get_by_id(cuenta_id)
            if cuenta is None or not cuenta.activo:
                raise AuthenticationError("Cuenta inválida.")
        return self._emitir_tokens(cuenta_id)

    async def obtener_perfil(
        self, *, cuenta_id: UUID, tenant_id: UUID
    ) -> tuple[CuentaWebDTO, list[PedidoDetalleDTO]]:
        from src.modules.pedidos.application.dtos import PedidoDTO
        from src.modules.pedidos.domain.ports import FiltrosPedido

        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cuenta = await uow.cuentas_web.get_by_id(cuenta_id)
            if cuenta is None:
                raise NotFoundError("Cuenta no encontrada.")
            cliente = await uow.clientes.get_by_cuenta(cuenta_id)
            pedidos: list[PedidoDTO] = []
            if cliente is not None:
                pedidos = [
                    PedidoDTO.from_entity(p)
                    for p in await uow.pedidos.listar(
                        FiltrosPedido(cliente_id=cliente.id)
                    )
                ]
            return CuentaWebDTO.from_entity(cuenta), pedidos

    async def editar_perfil(
        self, *, cuenta_id: UUID, nombre: str | None = None, telefono: str | None = None
    ) -> CuentaWebDTO:
        async with self._uow as uow:
            cuenta = await uow.cuentas_web.get_by_id(cuenta_id)
            if cuenta is None:
                raise NotFoundError("Cuenta no encontrada.")
            if nombre is not None:
                cuenta.nombre = nombre.strip() or None
            if telefono is not None:
                cuenta.telefono = telefono.strip() or None
            await uow.cuentas_web.update(cuenta)
            await uow.commit()
            return CuentaWebDTO.from_entity(cuenta)

    def _emitir_tokens(self, cuenta_id: UUID) -> TokensWebDTO:
        return TokensWebDTO(
            access_token=self._tokens.create_cliente_web_access(cuenta_id=cuenta_id),
            refresh_token=self._tokens.create_cliente_web_refresh(cuenta_id=cuenta_id),
        )

    async def _enviar(self, to: str, subject: str, html: str) -> None:
        try:
            await self._email.send(to=to, subject=subject, html=html)
        except Exception:  # noqa: BLE001 — email no debe romper el flujo
            logger.exception("No se pudo enviar el email a %s", to)


class CarritoUseCases:
    def __init__(self, uow: EcommerceUnitOfWork) -> None:
        self._uow = uow

    async def _get_or_create(
        self,
        uow: EcommerceUnitOfWork,
        tenant_id: UUID,
        cuenta_id: UUID | None,
        session_id: str | None,
    ) -> tuple[Carrito, bool]:
        carrito = None
        if cuenta_id is not None:
            carrito = await uow.carritos.get_by_cuenta(cuenta_id)
        elif session_id:
            carrito = await uow.carritos.get_by_session(session_id)
        if carrito is not None:
            return carrito, False
        if cuenta_id is None and not session_id:
            raise ValidationError("Se requiere cuenta autenticada o session_id.")
        return Carrito(
            tenant_id=tenant_id, cuenta_cliente_id=cuenta_id, session_id=session_id,
        ), True

    async def _persistir(self, uow, carrito: Carrito, es_nuevo: bool) -> None:  # noqa: ANN001
        if es_nuevo:
            await uow.carritos.add(carrito)
        else:
            await uow.carritos.update(carrito)

    async def obtener(
        self, *, tenant_id: UUID, cuenta_id: UUID | None = None, session_id: str | None = None
    ) -> CarritoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            carrito, es_nuevo = await self._get_or_create(uow, tenant_id, cuenta_id, session_id)
            if es_nuevo:
                await uow.carritos.add(carrito)
                await uow.commit()
            return CarritoDTO.from_entity(carrito)

    async def agregar_item(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        cuenta_id: UUID | None = None,
        session_id: str | None = None,
    ) -> CarritoDTO:
        if cantidad <= 0:
            raise ValidationError("La cantidad debe ser positiva.")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            producto = await uow.productos.get_by_id(producto_id)
            if producto is None or not producto.activo:
                raise NotFoundError("Producto no encontrado.")
            almacen = await uow.almacenes.get_principal()
            if almacen is not None:
                inv = await uow.inventario.get(producto_id, variante_id, almacen.id)
                if inv is not None and inv.disponible < cantidad:
                    raise StockInsuficienteError(
                        f"Stock insuficiente (disponible {inv.disponible})."
                    )
            carrito, es_nuevo = await self._get_or_create(uow, tenant_id, cuenta_id, session_id)
            carrito.set_item(
                producto_id=producto_id, cantidad=cantidad, variante_id=variante_id,
                nombre_snapshot=producto.nombre,
            )
            await self._persistir(uow, carrito, es_nuevo)
            await uow.commit()
            return CarritoDTO.from_entity(carrito)

    async def actualizar_cantidad(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        cantidad: int,
        variante_id: UUID | None = None,
        cuenta_id: UUID | None = None,
        session_id: str | None = None,
    ) -> CarritoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            carrito, es_nuevo = await self._get_or_create(uow, tenant_id, cuenta_id, session_id)
            if es_nuevo:
                raise NotFoundError("Carrito no encontrado.")
            carrito.actualizar_cantidad(producto_id, cantidad, variante_id)
            await uow.carritos.update(carrito)
            await uow.commit()
            return CarritoDTO.from_entity(carrito)

    async def eliminar_item(
        self,
        *,
        tenant_id: UUID,
        producto_id: UUID,
        variante_id: UUID | None = None,
        cuenta_id: UUID | None = None,
        session_id: str | None = None,
    ) -> CarritoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            carrito, es_nuevo = await self._get_or_create(uow, tenant_id, cuenta_id, session_id)
            if es_nuevo:
                raise NotFoundError("Carrito no encontrado.")
            carrito.eliminar(producto_id, variante_id)
            await uow.carritos.update(carrito)
            await uow.commit()
            return CarritoDTO.from_entity(carrito)

    async def vaciar(
        self, *, tenant_id: UUID, cuenta_id: UUID | None = None, session_id: str | None = None
    ) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            carrito, es_nuevo = await self._get_or_create(uow, tenant_id, cuenta_id, session_id)
            if es_nuevo:
                return
            carrito.vaciar()
            await uow.carritos.update(carrito)
            await uow.commit()

    async def fusionar_anonimo(
        self, *, tenant_id: UUID, cuenta_id: UUID, session_id: str
    ) -> CarritoDTO:
        """Al hacer login: fusiona el carrito anónimo (session_id) con el de la cuenta."""
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            anonimo = await uow.carritos.get_by_session(session_id)
            cuenta_carrito = await uow.carritos.get_by_cuenta(cuenta_id)
            if anonimo is None:
                if cuenta_carrito is None:
                    cuenta_carrito = Carrito(tenant_id=tenant_id, cuenta_cliente_id=cuenta_id)
                    await uow.carritos.add(cuenta_carrito)
                    await uow.commit()
                return CarritoDTO.from_entity(cuenta_carrito)
            if cuenta_carrito is None:
                anonimo.cuenta_cliente_id = cuenta_id
                anonimo.session_id = None
                await uow.carritos.update(anonimo)
                await uow.commit()
                return CarritoDTO.from_entity(anonimo)
            cuenta_carrito.fusionar(anonimo)
            await uow.carritos.update(cuenta_carrito)
            await uow.carritos.delete(anonimo.id)
            await uow.commit()
            return CarritoDTO.from_entity(cuenta_carrito)


class CheckoutUseCase:
    """Convierte el carrito en pedido (canal=ecommerce) reusando CrearPedido, vacía
    el carrito y notifica al staff por email."""

    def __init__(
        self,
        uow: EcommerceUnitOfWork,
        crear_pedido: CrearPedidoUseCase,
        generar_whatsapp: GenerarMensajeWhatsAppUseCase,
        email_sender: EmailSender,
    ) -> None:
        self._uow = uow
        self._crear_pedido = crear_pedido
        self._whatsapp = generar_whatsapp
        self._email = email_sender

    async def execute(
        self, *, tenant_id: UUID, cuenta_id: UUID, session_id: str | None = None
    ) -> tuple[PedidoDetalleDTO, str]:
        # 1) Resolver cuenta + carrito + Cliente del tenant (vínculo).
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cuenta = await uow.cuentas_web.get_by_id(cuenta_id)
            if cuenta is None:
                raise NotFoundError("Cuenta no encontrada.")
            carrito = await uow.carritos.get_by_cuenta(cuenta_id)
            if carrito is None and session_id:
                carrito = await uow.carritos.get_by_session(session_id)
            if carrito is None or not carrito.items:
                raise ValidationError("El carrito está vacío.")
            cliente = await ensure_cliente_para_cuenta(uow, cuenta, tenant_id)
            cliente_id = cliente.id
            items = [
                ItemPedidoInput(
                    producto_id=i.producto_id, cantidad=i.cantidad,
                    variante_id=i.variante_id,
                )
                for i in carrito.items
            ]
            emails_staff = [u.email for u in await uow.usuarios.listar() if u.activo]
            await uow.commit()

        # 2) Crear el pedido (transacción propia: reserva stock, recalcula precios).
        pedido = await self._crear_pedido.execute(
            tenant_id=tenant_id, canal="ecommerce", items=items, cliente_id=cliente_id,
        )

        # 3) Vaciar el carrito.
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            c = await uow.carritos.get_by_cuenta(cuenta_id)
            if c is not None:
                c.vaciar()
                await uow.carritos.update(c)
                await uow.commit()

        # 4) URL de WhatsApp para coordinar.
        url = ""
        try:
            url = await self._whatsapp.execute(
                tenant_id=tenant_id, pedido_id=pedido.pedido.id
            )
        except Exception:  # noqa: BLE001 — sin WhatsApp configurado, el pedido igual existe
            logger.warning("No se pudo generar la URL de WhatsApp del pedido.")

        # 5) Email de nuevo pedido al staff (best-effort).
        await self._notificar(emails_staff, pedido)
        return pedido, url

    async def _notificar(self, emails: list[str], pedido: PedidoDetalleDTO) -> None:
        if not emails:
            return
        html = (
            f"<p>Nuevo pedido <b>{pedido.pedido.numero_pedido}</b> por la tienda online.</p>"
            f"<p>Total: {pedido.pedido.total} {pedido.pedido.moneda}</p>"
            f"<p>Ítems: {len(pedido.items)}</p>"
        )
        for to in emails:
            try:
                await self._email.send(
                    to=to, subject=f"Nuevo pedido {pedido.pedido.numero_pedido}", html=html
                )
            except Exception:  # noqa: BLE001
                logger.exception("No se pudo notificar el pedido a %s", to)
