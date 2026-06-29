# Iteración 02 — Backend WEBBY (Parte 2 de 3)

**Estado:** ✅ Completada y verificada — **56 tests verdes** (33 unitarios + 23 integración).
**Fecha:** Junio 2026.
**Plan de referencia:** `context/plans/plan_parte2.md`.

## Objetivo

Construir el backend de negocio sobre las bases de la Parte 1: completar `catalogo` y
agregar `precios`, `inventario`, `crm` y `pedidos`, más soporte mínimo `organizacion` y
`ecommerce_config`. Todo respetando la arquitectura hexagonal por módulo y el
aislamiento multi-tenant con RLS.

## Qué se construyó

### Módulos nuevos / completados (cada uno con domain · application · infrastructure)
- **organizacion** (soporte): `Sucursal`, `Almacen` + `get_principal`. Sin endpoints.
- **catalogo** (completado desde stub): `Categoria` (árbol), `Marca`, `Producto` (ampliado
  con peso/dimensiones/metadatos_seo), `ProductoVariante`, `ProductoImagen`,
  `ProductoRelacion`, `Etiqueta`. **Full-text search** con columna `tsvector` generada
  (`spanish`) + índice GIN. Soft-delete, slug único, recomendaciones (`combina_con`).
- **precios**: `ListaDePrecios` (invariante: una sola default), `Precio` (con vigencia).
  **Strategy Pattern**: `PrecioStrategy` (port en `shared/domain/ports`) +
  `PrecioPublicoStrategy` / `PrecioProfesionalStrategy` + `PrecioResolverSQL`
  (`precios/infrastructure`). El módulo es dueño de `cliente_listas_precios`.
- **inventario**: `Inventario` (disponible = actual − reservado), `MovimientoInventario`
  **append-only**, `StockInsuficienteError`. `InventarioService` (operaciones de stock
  que corren dentro de una transacción ajena, sin commit) + use cases standalone
  (ajuste, entrada, stock, movimientos, alertas).
- **crm**: `Cliente` (código `CLI-NNNNN` autogenerado), `ClienteDireccion`,
  `ClienteContacto`, `Segmento`/`ClienteSegmento`. Import de clientes desde Excel
  (openpyxl) con savepoint por fila y reporte creados/actualizados/fallidos.
  `AsignarListaDePrecios` (activa precio profesional).
- **pedidos** (núcleo): `Pedido` (máquina de estados validada en dominio), `PedidoItem`
  (snapshots inmutables), `PedidoEstadoHistorial`. **Factory** `CrearPedido` (valida y
  reserva stock, aplica precios vía Strategy, genera `PED-{año}-{NNNNN}`). **Unit of
  Work** en `ConfirmarVenta` (estado + salida de stock + movimiento + historial, atómico)
  y `CancelarPedido` (libera reservas). **Builder** `WhatsAppMensajeBuilder` (texto + URL
  `wa.me`). Venta presencial (crea confirmado directo). Reordenar.

### Migración `0002`
Crea todas las tablas nuevas + amplía `productos` (tsvector/GIN), con índices únicos
compuestos con `tenant_id`, RLS `FORCE` + policy `tenant_isolation` en cada tabla.

### Seed
Extendido e idempotente: sucursal/almacén principal, listas "Precio Público" (default)
y "Precio Profesional", categorías Corporal/Facial/Aparatología, `ecommerce_config`
(WhatsApp).

## Patrones de diseño aplicados
Repository (todos los módulos) · **Unit of Work** (ConfirmarVenta/CancelarPedido) ·
**Strategy** (precios) · **Factory** (CrearPedido) · **Builder** (WhatsApp).

## Decisiones y notas
- **Entrega con checkpoint**: Bloque A (camino crítico) verificado antes del Bloque B (CRM
  completo). Resultado final unificado: 56 tests verdes.
- **Use cases agrupados por agregado** (servicios de aplicación) en módulos con muchas
  operaciones (catálogo, CRM) para reducir boilerplate, manteniendo DI sobre ports.
- **Una sola migración 0002** con todas las tablas (los FK `pedidos→clientes` resuelven);
  el código del CRM completo llegó en el Bloque B sin nueva migración.
- `ecommerce_config` mínima vive temporalmente en `pedidos/infrastructure`; en Parte 3
  pasará a un módulo e-commerce propio.
- Generación de `codigo_cliente` y `numero_pedido`: MAX+1 por tenant dentro de la
  transacción (caveat de concurrencia: un escritor en MVP; secuencia/advisory-lock a futuro).

## Verificación
- `poetry run alembic upgrade head` aplica `0001`+`0002` sin errores.
- `poetry run pytest` → **56 passed**. Tests destacados:
  - `test_confirmar_venta_uow.py`: atomicidad (estado+stock+movimiento) y **rollback total**
    si un ítem falla a mitad.
  - `test_stock_insuficiente.py`, `test_precios_strategy.py`, `test_rls_pedidos.py`,
    `test_catalogo_busqueda.py`, `test_crm.py` (import Excel + RLS).
- App levanta con 50 endpoints (`/docs`).

## Fuera de alcance (Parte 3)
OAuth2 Google + `cuentas_clientes_web` (checkout público con login de cliente), adapters
reales Cloudinary + Resend, carritos e-commerce, endurecimiento RLS/pooling para Neon,
programa de puntos / agente IA / CMS.
