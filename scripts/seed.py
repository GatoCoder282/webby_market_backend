"""Bootstrap / seed inicial (idempotente).

Crea/asegura el tenant piloto (Piel Radiante BO) con: módulos, roles de sistema,
usuario admin, sucursal + almacén principal, listas de precios (Público default y
Profesional), categorías (Corporal/Facial/Aparatología) y config de WhatsApp.

Uso:
    poetry run python -m scripts.seed            # idempotente (no borra nada)
    poetry run python -m scripts.seed --clean    # borra datos de prueba y re-siembra
"""

from __future__ import annotations

import argparse
import asyncio

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select, text

from src.config.database import AsyncSessionLocal, engine
from src.modules.catalogo.domain.entities import Categoria, Producto
from src.modules.crm.domain.entities import Cliente, formatear_codigo_cliente
from src.modules.inventario.domain.entities import Inventario
from src.modules.organizacion.domain.entities import Almacen, Sucursal
from src.modules.pedidos.domain.entities import Pedido, PedidoItem
from src.modules.pedidos.infrastructure.models import EcommerceConfigModel
from src.modules.precios.domain.entities import ListaDePrecios, Precio
from src.modules.tenants.domain.entities import Tenant, TenantModulo
from src.modules.usuarios.domain.entities import Rol, Usuario, UsuarioRol
from src.shared.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.infrastructure.security.bcrypt_hasher import BcryptPasswordHasher

TENANT_NOMBRE = "Piel Radiante BO"
TENANT_SLUG = "piel-radiante-bo"
ADMIN_EMAIL = "admin@pielradiante.bo"
ADMIN_PASSWORD = "Admin12345"  # noqa: S105 — dev; cambiar en prod
WHATSAPP = "59167405100"
CATEGORIAS = [("Corporal", "corporal"), ("Facial", "facial"), ("Aparatología", "aparatologia")]
VENDEDOR_EMAIL = "vendedor@pielradiante.bo"
VENDEDOR_PASSWORD = "Vendedor12345"  # noqa: S105 — dev

# Productos demo: (sku, nombre, cat_slug, descripcion, stock, minimo, precio_pub, precio_pro, activo)
PRODUCTOS_DEMO = [
    ("PR-COR-001", "Crema Reductora Corporal", "corporal", "Crema reductora con cafeína y centella asiática.", 40, 10, "120", "90", True),
    ("PR-COR-002", "Aceite de Masaje Relajante", "corporal", "Aceite con almendras y lavanda.", 8, 10, "85", "65", True),
    ("PR-COR-003", "Exfoliante Corporal de Café", "corporal", "Exfoliante natural de café y azúcar.", 0, 5, "70", "55", True),
    ("PR-COR-004", "Gel Anticelulítico", "corporal", "Gel frío anticelulítico de uso diario.", 25, 8, "95", "72", True),
    ("PR-FAC-001", "Sérum Vitamina C", "facial", "Sérum antioxidante con vitamina C estabilizada.", 50, 12, "150", "115", True),
    ("PR-FAC-002", "Crema Hidratante Facial", "facial", "Hidratación profunda con ácido hialurónico.", 30, 10, "110", "85", True),
    ("PR-FAC-003", "Mascarilla de Colágeno", "facial", "Mascarilla en lámina con colágeno marino.", 6, 10, "60", "45", True),
    ("PR-FAC-004", "Protector Solar FPS50", "facial", "Protección UVA/UVB de amplio espectro.", 18, 6, "95", "70", True),
    ("PR-FAC-005", "Tónico Facial Equilibrante", "facial", "Tónico sin alcohol con agua de rosas.", 22, 8, "65", "50", True),
    ("PR-APA-001", "Gel Conductor para Ultrasonido", "aparatologia", "Gel conductor hipoalergénico 1L.", 35, 10, "45", "35", True),
    ("PR-APA-002", "Electrodos Adhesivos (pack x4)", "aparatologia", "Electrodos reutilizables para electroestimulación.", 12, 15, "40", "30", True),
    ("PR-APA-003", "Kit Repuestos Radiofrecuencia", "aparatologia", "Repuestos para equipo de radiofrecuencia.", 5, 3, "320", "260", False),
]

# Clientes demo: (nombre, apellido, tipo, email, telefono, razon_social, nit_ci, profesion, titulo, whatsapp)
CLIENTES_DEMO = [
    ("Ana", "López", "publico", "ana.lopez@example.com", "70011001", None, None, None, None, None),
    ("Carlos", "Gutiérrez", "publico", "carlos.gutierrez@example.com", "70011002", None, None, None, None, None),
    ("Lucía", "Vargas", "publico", "lucia.vargas@example.com", "70011003", None, None, None, None, None),
    ("María", "Fernández", "profesional", "maria.fernandez@example.com", "70022001", None, "5123456", "Cosmetología", "Dra.", "59170022001"),
    ("Pedro", "Rojas", "profesional", "pedro.rojas@example.com", "70022002", None, "5234567", "Estética", "Lic.", "59170022002"),
    ("Gabriela", "Méndez", "profesional", "gabriela.mendez@example.com", "70022003", None, "5345678", "Dermatología", "Dra.", "59170022003"),
    ("Spa Belleza Total", None, "empresa", "contacto@belleza-total.com", "33344400", "Spa Belleza Total S.R.L.", "1023456789", None, None, "59133344400"),
    ("Clínica Estética Renacer", None, "empresa", "info@renacer.com", "33344401", "Clínica Renacer S.R.L.", "1034567890", None, None, "59133344401"),
]


async def _crear_pedido_demo(uow, tenant, almacen, lista, anio, *, cliente, items) -> None:
    correlativo = await uow.pedidos.proximo_numero(anio)
    numero = f"PED-{anio}-{correlativo:05d}"
    pedido = Pedido(
        tenant_id=tenant.id, numero_pedido=numero, canal="presencial",
        estado="confirmado", cliente_id=cliente.id,
        lista_precios_id=lista.id if lista else None, moneda="BOB",
    )
    await uow.pedidos.add(pedido)
    for producto, cantidad, precio in items:
        item = PedidoItem(
            tenant_id=tenant.id, pedido_id=pedido.id, producto_id=producto.id,
            nombre_snapshot=producto.nombre, precio_snapshot=Decimal(precio),
            cantidad=cantidad,
        )
        item.calcular_subtotal()
        pedido.items.append(item)
        await uow.pedidos.add_item(item)
    pedido.recalcular_totales()
    await uow.pedidos.update(pedido)


async def _seed_demo(uow, tenant, hasher) -> None:
    """Datos de prueba para Inventario y Clientes (idempotente)."""
    # Usuario vendedor (para testear RBAC).
    vendedor_rol = await uow.roles.get_by_nombre("vendedor")
    if vendedor_rol and await uow.usuarios.get_by_email(VENDEDOR_EMAIL) is None:
        vendedor = Usuario(
            tenant_id=tenant.id, email=VENDEDOR_EMAIL,
            password_hash=hasher.hash(VENDEDOR_PASSWORD), nombre="Vale",
            apellido="Vendedora", must_change_password=False,
        )
        await uow.usuarios.add(vendedor)
        await uow.roles.asignar_a_usuario(
            UsuarioRol(tenant_id=tenant.id, usuario_id=vendedor.id, rol_id=vendedor_rol.id)
        )

    # Si ya existen los productos demo, no re-sembrar.
    if await uow.productos.get_by_sku("PR-COR-001") is not None:
        return

    cats = {c.slug: c for c in await uow.categorias.listar()}
    almacen = await uow.almacenes.get_principal()
    lista_pub = await uow.precios.get_default_lista()
    listas = await uow.precios.listar_listas()
    lista_pro = next((lst for lst in listas if lst.nombre == "Precio Profesional"), None)
    if almacen is None or lista_pub is None:
        return

    productos_por_sku: dict[str, Producto] = {}
    for sku, nombre, cat_slug, desc, stock, minimo, p_pub, p_pro, activo in PRODUCTOS_DEMO:
        cat = cats.get(cat_slug)
        producto = Producto(
            tenant_id=tenant.id, sku=sku, nombre=nombre, slug=sku.lower(),
            descripcion=desc, categoria_id=cat.id if cat else None, activo=activo,
        )
        await uow.productos.add(producto)
        productos_por_sku[sku] = producto
        await uow.inventario.add(Inventario(
            tenant_id=tenant.id, producto_id=producto.id, almacen_id=almacen.id,
            stock_actual=stock, stock_minimo=minimo,
        ))
        await uow.precios.upsert_precio(Precio(
            tenant_id=tenant.id, producto_id=producto.id,
            lista_precios_id=lista_pub.id, precio=Decimal(p_pub),
        ))
        if lista_pro is not None:
            await uow.precios.upsert_precio(Precio(
                tenant_id=tenant.id, producto_id=producto.id,
                lista_precios_id=lista_pro.id, precio=Decimal(p_pro),
            ))

    clientes_por_email: dict[str, Cliente] = {}
    for nombre, apellido, tipo, email, tel, razon, nit, prof, titulo, wa in CLIENTES_DEMO:
        codigo = formatear_codigo_cliente(await uow.clientes.proximo_codigo_num())
        cliente = Cliente(
            tenant_id=tenant.id, codigo_cliente=codigo, nombre=nombre, apellido=apellido,
            tipo=tipo, email=email, telefono=tel, razon_social=razon, nit_ci=nit,
            profesion=prof, titulo=titulo, whatsapp=wa, origen="seed",
        )
        await uow.clientes.add(cliente)
        clientes_por_email[email] = cliente

    if lista_pro is not None:
        for email in ("maria.fernandez@example.com", "gabriela.mendez@example.com"):
            c = clientes_por_email.get(email)
            if c is not None:
                await uow.precios.asignar_lista_a_cliente(c.id, lista_pro.id)

    anio = datetime.now(timezone.utc).year
    await _crear_pedido_demo(
        uow, tenant, almacen, lista_pub, anio,
        cliente=clientes_por_email["ana.lopez@example.com"],
        items=[
            (productos_por_sku["PR-FAC-001"], 1, "150"),
            (productos_por_sku["PR-FAC-002"], 2, "110"),
        ],
    )
    await _crear_pedido_demo(
        uow, tenant, almacen, lista_pro or lista_pub, anio,
        cliente=clientes_por_email["maria.fernandez@example.com"],
        items=[
            (productos_por_sku["PR-COR-001"], 3, "90"),
            (productos_por_sku["PR-APA-001"], 5, "35"),
        ],
    )


async def seed() -> None:
    hasher = BcryptPasswordHasher()

    async with SqlAlchemyUnitOfWork(AsyncSessionLocal) as uow:
        tenant = await uow.tenants.get_by_slug(TENANT_SLUG)
        nuevo = tenant is None
        if tenant is None:
            tenant = Tenant(
                nombre=TENANT_NOMBRE, slug=TENANT_SLUG, plan="free", estado="activo"
            )
            await uow.tenants.add(tenant)

        await uow.set_tenant(tenant.id)

        if nuevo:
            for modulo in ("ecommerce", "crm"):
                await uow.tenants.add_modulo(
                    TenantModulo(tenant_id=tenant.id, modulo=modulo)
                )

        # Roles de sistema
        admin_rol = await uow.roles.get_by_nombre("admin")
        if admin_rol is None:
            admin_rol = Rol(
                tenant_id=tenant.id, nombre="admin", es_sistema=True,
                permisos={"all": True},
            )
            await uow.roles.add(admin_rol)
        if await uow.roles.get_by_nombre("vendedor") is None:
            await uow.roles.add(
                Rol(tenant_id=tenant.id, nombre="vendedor", es_sistema=True)
            )

        # Usuario admin
        if await uow.usuarios.get_by_email(ADMIN_EMAIL) is None:
            admin = Usuario(
                tenant_id=tenant.id, email=ADMIN_EMAIL,
                password_hash=hasher.hash(ADMIN_PASSWORD), nombre="Admin",
                apellido="Piel Radiante", must_change_password=False,
            )
            await uow.usuarios.add(admin)
            await uow.roles.asignar_a_usuario(
                UsuarioRol(tenant_id=tenant.id, usuario_id=admin.id, rol_id=admin_rol.id)
            )

        # Sucursal + almacén principal
        sucursal = await uow.sucursales.get_principal()
        if sucursal is None:
            sucursal = Sucursal(
                tenant_id=tenant.id, nombre="Sucursal Principal",
                ciudad="Santa Cruz", es_principal=True,
            )
            await uow.sucursales.add(sucursal)
        if await uow.almacenes.get_principal() is None:
            await uow.almacenes.add(
                Almacen(
                    tenant_id=tenant.id, sucursal_id=sucursal.id,
                    nombre="Almacén Principal",
                )
            )

        # Listas de precios
        if await uow.precios.get_default_lista() is None:
            await uow.precios.add_lista(
                ListaDePrecios(tenant_id=tenant.id, nombre="Precio Público", es_default=True)
            )
        nombres_listas = {lista.nombre for lista in await uow.precios.listar_listas()}
        if "Precio Profesional" not in nombres_listas:
            await uow.precios.add_lista(
                ListaDePrecios(
                    tenant_id=tenant.id, nombre="Precio Profesional",
                    tipo_cliente="profesional",
                )
            )

        # Categorías
        slugs_existentes = {c.slug for c in await uow.categorias.listar()}
        for nombre, slug in CATEGORIAS:
            if slug not in slugs_existentes:
                await uow.categorias.add(
                    Categoria(tenant_id=tenant.id, nombre=nombre, slug=slug)
                )

        # ecommerce_config (WhatsApp)
        existe_config = (
            await uow.session.execute(
                select(EcommerceConfigModel).where(
                    EcommerceConfigModel.tenant_id == tenant.id
                )
            )
        ).scalar_one_or_none()
        if existe_config is None:
            uow.session.add(
                EcommerceConfigModel(tenant_id=tenant.id, whatsapp_numero=WHATSAPP)
            )

        # puntos_config (programa de puntos INACTIVO por defecto; estructura lista,
        # sin lógica — Parte 3 Bloque D). Insert vía SQL: no hay modelo aún.
        existe_puntos = (
            await uow.session.execute(
                text("SELECT 1 FROM puntos_config WHERE tenant_id = :t"),
                {"t": str(tenant.id)},
            )
        ).first()
        if existe_puntos is None:
            await uow.session.execute(
                text("INSERT INTO puntos_config (tenant_id, activo) VALUES (:t, false)"),
                {"t": str(tenant.id)},
            )

        # Datos demo (Iter 2): vendedor, productos+stock+precios, clientes, pedidos.
        await _seed_demo(uow, tenant, hasher)

        await uow.commit()

    print("[seed] Completado (idempotente).")
    print(f"        tenant_slug = {TENANT_SLUG}")
    print(f"        email       = {ADMIN_EMAIL}")
    print(f"        password    = {ADMIN_PASSWORD}  (si ya lo cambiaste, usá el nuevo)")


async def clean() -> None:
    """Borra TODOS los datos (truncate) para re-sembrar dev desde cero.

    webby_app es dueño de las tablas (las creó vía alembic), por eso puede truncar
    aunque tengan RLS FORCE (TRUNCATE no es una operación de fila).
    """
    from src.shared.infrastructure.persistence.base_model import Base

    tablas = [t for t in Base.metadata.tables if t != "alembic_version"]
    async with engine.begin() as conn:
        await conn.execute(
            text(f"TRUNCATE {', '.join(tablas)} RESTART IDENTITY CASCADE")
        )
    print(f"[seed] --clean: {len(tablas)} tablas truncadas.")


async def main(do_clean: bool) -> None:
    try:
        if do_clean:
            await clean()
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed del tenant piloto WEBBY.")
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Borra todos los datos (truncate) antes de sembrar.",
    )
    args = parser.parse_args()
    asyncio.run(main(args.clean))
