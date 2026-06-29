"""Use cases del módulo CRM (capa application).

Bloque A: Crear/Obtener/Listar clientes + AsignarListaDePrecios. El resto
(Editar/Desactivar, direcciones, contactos, segmentos, import Excel) en Bloque B.
"""

from __future__ import annotations

from uuid import UUID

import io

from src.modules.crm.application.dtos import (
    ClienteDTO,
    ClienteDetalleDTO,
    ContactoDTO,
    DireccionDTO,
    ImportResultDTO,
    SegmentoDTO,
)
from src.modules.crm.application.unit_of_work import CrmUnitOfWork
from src.modules.crm.domain.entities import (
    TIPOS_CLIENTE,
    Cliente,
    ClienteContacto,
    ClienteDireccion,
    Segmento,
    formatear_codigo_cliente,
)
from src.modules.crm.domain.ports import FiltrosCliente
from src.shared.domain.exceptions import (
    ConflictError,
    NotFoundError,
    ValidationError,
)


class CrearClienteUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        nombre: str,
        tipo: str = "publico",
        apellido: str | None = None,
        razon_social: str | None = None,
        email: str | None = None,
        telefono: str | None = None,
        whatsapp: str | None = None,
        nit_ci: str | None = None,
        profesion: str | None = None,
        titulo: str | None = None,
        origen: str = "presencial",
    ) -> ClienteDTO:
        if tipo not in TIPOS_CLIENTE:
            raise ValidationError(f"Tipo de cliente inválido: {tipo}")
        email_norm = email.strip().lower() if email else None
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if email_norm and await uow.clientes.get_by_email(email_norm) is not None:
                raise ConflictError("Ya existe un cliente con ese email en este tenant.")
            codigo = formatear_codigo_cliente(await uow.clientes.proximo_codigo_num())
            cliente = Cliente(
                tenant_id=tenant_id, codigo_cliente=codigo, nombre=nombre.strip(),
                tipo=tipo, apellido=apellido, razon_social=razon_social, email=email_norm,
                telefono=telefono, whatsapp=whatsapp, nit_ci=nit_ci, profesion=profesion,
                titulo=titulo, origen=origen,
            )
            await uow.clientes.add(cliente)
            await uow.commit()
            return ClienteDTO.from_entity(cliente)


class ObtenerClienteUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, cliente_id: UUID) -> ClienteDetalleDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cliente = await uow.clientes.get_by_id(cliente_id)
            if cliente is None:
                raise NotFoundError("Cliente no encontrado.")
            lista_precios_id = await uow.precios.get_lista_asignada(cliente_id)
            return ClienteDetalleDTO.from_entity(cliente, lista_precios_id)


class ListarClientesUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        tipo: str | None = None,
        busqueda: str | None = None,
    ) -> list[ClienteDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            clientes = await uow.clientes.listar(
                FiltrosCliente(tipo=tipo, busqueda=busqueda)
            )
            return [ClienteDTO.from_entity(c) for c in clientes]


class AsignarListaDePreciosUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self, *, tenant_id: UUID, cliente_id: UUID, lista_id: UUID
    ) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.clientes.get_by_id(cliente_id) is None:
                raise NotFoundError("Cliente no encontrado.")
            if await uow.precios.get_lista(lista_id) is None:
                raise NotFoundError("Lista de precios no encontrada.")
            await uow.precios.asignar_lista_a_cliente(cliente_id, lista_id)
            await uow.commit()


class EditarClienteUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(
        self,
        *,
        tenant_id: UUID,
        cliente_id: UUID,
        nombre: str | None = None,
        apellido: str | None = None,
        telefono: str | None = None,
        whatsapp: str | None = None,
        tipo: str | None = None,
        notas: str | None = None,
    ) -> ClienteDTO:
        if tipo is not None and tipo not in TIPOS_CLIENTE:
            raise ValidationError(f"Tipo de cliente inválido: {tipo}")
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cliente = await uow.clientes.get_by_id(cliente_id)
            if cliente is None:
                raise NotFoundError("Cliente no encontrado.")
            if nombre is not None:
                cliente.nombre = nombre.strip()
            if apellido is not None:
                cliente.apellido = apellido
            if telefono is not None:
                cliente.telefono = telefono
            if whatsapp is not None:
                cliente.whatsapp = whatsapp
            if tipo is not None:
                cliente.tipo = tipo
            if notas is not None:
                cliente.notas = notas
            await uow.clientes.update(cliente)
            await uow.commit()
            return ClienteDTO.from_entity(cliente)


class DesactivarClienteUseCase:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, cliente_id: UUID) -> ClienteDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            cliente = await uow.clientes.get_by_id(cliente_id)
            if cliente is None:
                raise NotFoundError("Cliente no encontrado.")
            cliente.activo = False
            await uow.clientes.update(cliente)
            await uow.commit()
            return ClienteDTO.from_entity(cliente)


class DireccionUseCases:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def agregar(
        self,
        *,
        tenant_id: UUID,
        cliente_id: UUID,
        direccion_completa: str,
        nombre: str | None = None,
        ciudad: str | None = None,
        es_principal: bool = False,
    ) -> DireccionDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.clientes.get_by_id(cliente_id) is None:
                raise NotFoundError("Cliente no encontrado.")
            existentes = await uow.clientes.list_direcciones(cliente_id)
            principal = es_principal or len(existentes) == 0
            if principal:
                await uow.clientes.clear_direccion_principal(cliente_id)
            direccion = ClienteDireccion(
                tenant_id=tenant_id, cliente_id=cliente_id,
                direccion_completa=direccion_completa, nombre=nombre, ciudad=ciudad,
                es_principal=principal,
            )
            await uow.clientes.add_direccion(direccion)
            await uow.commit()
            return DireccionDTO.from_entity(direccion)

    async def editar(
        self,
        *,
        tenant_id: UUID,
        direccion_id: UUID,
        direccion_completa: str | None = None,
        nombre: str | None = None,
        ciudad: str | None = None,
        es_principal: bool | None = None,
    ) -> DireccionDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            direccion = await uow.clientes.get_direccion(direccion_id)
            if direccion is None:
                raise NotFoundError("Dirección no encontrada.")
            if direccion_completa is not None:
                direccion.direccion_completa = direccion_completa
            if nombre is not None:
                direccion.nombre = nombre
            if ciudad is not None:
                direccion.ciudad = ciudad
            if es_principal:
                await uow.clientes.clear_direccion_principal(direccion.cliente_id)
                direccion.es_principal = True
            await uow.clientes.update_direccion(direccion)
            await uow.commit()
            return DireccionDTO.from_entity(direccion)

    async def eliminar(self, *, tenant_id: UUID, direccion_id: UUID) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            await uow.clientes.delete_direccion(direccion_id)
            await uow.commit()


class ContactoUseCases:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def agregar(
        self,
        *,
        tenant_id: UUID,
        cliente_id: UUID,
        nombre: str,
        cargo: str | None = None,
        email: str | None = None,
        telefono: str | None = None,
        es_principal: bool = False,
    ) -> ContactoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.clientes.get_by_id(cliente_id) is None:
                raise NotFoundError("Cliente no encontrado.")
            existentes = await uow.clientes.list_contactos(cliente_id)
            contacto = ClienteContacto(
                tenant_id=tenant_id, cliente_id=cliente_id, nombre=nombre.strip(),
                cargo=cargo, email=email, telefono=telefono,
                es_principal=es_principal or len(existentes) == 0,
            )
            await uow.clientes.add_contacto(contacto)
            await uow.commit()
            return ContactoDTO.from_entity(contacto)

    async def eliminar(self, *, tenant_id: UUID, contacto_id: UUID) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            await uow.clientes.delete_contacto(contacto_id)
            await uow.commit()


class SegmentoUseCases:
    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def crear(
        self, *, tenant_id: UUID, nombre: str, descripcion: str | None = None
    ) -> SegmentoDTO:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            segmento = Segmento(
                tenant_id=tenant_id, nombre=nombre.strip(), descripcion=descripcion
            )
            await uow.segmentos.add(segmento)
            await uow.commit()
            return SegmentoDTO.from_entity(segmento)

    async def listar(self, *, tenant_id: UUID) -> list[SegmentoDTO]:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            return [SegmentoDTO.from_entity(s) for s in await uow.segmentos.listar()]

    async def asignar_cliente(
        self, *, tenant_id: UUID, segmento_id: UUID, cliente_id: UUID
    ) -> None:
        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            if await uow.segmentos.get_by_id(segmento_id) is None:
                raise NotFoundError("Segmento no encontrado.")
            if await uow.clientes.get_by_id(cliente_id) is None:
                raise NotFoundError("Cliente no encontrado.")
            await uow.segmentos.asignar_cliente(segmento_id, cliente_id)
            await uow.commit()


class ImportarClientesDesdeExcelUseCase:
    """Parsea un .xlsx (columnas: nombre, apellido, email, telefono, tipo), crea o
    actualiza por email, y devuelve un reporte. Cada fila va en un savepoint para
    que un error no aborte toda la importación."""

    def __init__(self, uow: CrmUnitOfWork) -> None:
        self._uow = uow

    async def execute(self, *, tenant_id: UUID, contenido: bytes) -> ImportResultDTO:
        from openpyxl import load_workbook

        libro = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        hoja = libro.active
        filas = list(hoja.iter_rows(values_only=True))
        libro.close()
        if not filas:
            return ImportResultDTO(creados=0, actualizados=0)

        encabezados = [str(h).strip().lower() if h else "" for h in filas[0]]
        idx = {h: i for i, h in enumerate(encabezados)}

        def celda(fila: tuple, col: str) -> str | None:
            i = idx.get(col)
            if i is None or i >= len(fila) or fila[i] is None:
                return None
            valor = str(fila[i]).strip()
            return valor or None

        creados = actualizados = 0
        fallidos: list[dict] = []

        async with self._uow as uow:
            await uow.set_tenant(tenant_id)
            for n_fila, fila in enumerate(filas[1:], start=2):
                try:
                    async with uow.session.begin_nested():
                        nombre = celda(fila, "nombre")
                        if not nombre:
                            raise ValueError("La columna 'nombre' es obligatoria.")
                        email = celda(fila, "email")
                        email = email.lower() if email else None
                        tipo = celda(fila, "tipo") or "publico"
                        if tipo not in TIPOS_CLIENTE:
                            tipo = "publico"
                        existente = (
                            await uow.clientes.get_by_email(email) if email else None
                        )
                        if existente is not None:
                            existente.nombre = nombre
                            existente.apellido = celda(fila, "apellido")
                            existente.telefono = celda(fila, "telefono")
                            existente.tipo = tipo
                            await uow.clientes.update(existente)
                            actualizados += 1
                        else:
                            codigo = formatear_codigo_cliente(
                                await uow.clientes.proximo_codigo_num()
                            )
                            await uow.clientes.add(Cliente(
                                tenant_id=tenant_id, codigo_cliente=codigo, nombre=nombre,
                                apellido=celda(fila, "apellido"), email=email,
                                telefono=celda(fila, "telefono"), tipo=tipo,
                                origen="importacion",
                            ))
                            creados += 1
                except Exception as exc:  # noqa: BLE001
                    fallidos.append({"fila": n_fila, "error": str(exc)})
            await uow.commit()

        return ImportResultDTO(creados=creados, actualizados=actualizados, fallidos=fallidos)
