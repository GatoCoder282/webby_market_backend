# PROMPT — Backend WEBBY · Parte 2 de 3
 
## Carpetas de contexto
 
Antes de arrancar, revisá el contenido de la carpeta `context/` para entender el estado
actual del proyecto:
 
- `context/` — documentación base del proyecto (requerimientos y modelo de datos)
- `context/plans/` — guardá aquí el plan detallado de esta iteración **antes** de escribir código, osea el plan que generaremos ahora. y asi en cada iteracion
- `context/iterations/` — guardá aquí el documento final de lo construido **al terminar** esta iteración, seria la docuementacion de desarrollo de lo que se hizo.
- `context/prompts/` — aquí se guardan los **prompts antes de cada iteracion**, en esta iteración tendrias que tomar el spec_segunda_teracion y asi progresivamente
**Flujo obligatorio:**
1. Leer todo el contenido de `context/` para entender el estado actual
2. Lee el prompt indicado para generar el plan de desarrollo/implementacion.
3. Generar el plan de implementación → guardarlo en `context/plans/plan_parte2.md`
4. Implementar siguiendo el plan
5. Al terminar, generar el documento de cierre → guardarlo en `context/iterations/iteracion_02.md`
---
 
## Contexto del proyecto
 
**Webby** es una plataforma SaaS multi-tenant para PYMES bolivianas. Arquitectura hexagonal
organizada por módulo (module-first). Primer tenant piloto: **Piel Radiante BO**
(distribuidora de cosmetología profesional).
 
La **Parte 1** dejó construido y verificado:
- Config, shared (domain bases, ports transversales, UoW, adapters bcrypt/JWT, deps/RBAC)
- Módulos `tenants` y `usuarios` con sus 3 capas completas
- Auth: login email/password, JWT access (15min) + refresh opaco rotativo hasheado en `sesiones`
- RLS completo con `FORCE ROW LEVEL SECURITY` validado a nivel SQL en tests
- 21/21 tests verdes (12 unit + 9 integración)
- Stub mínimo de `catalogo`
La **Parte 2** (esta ejecución) completa casi todo el backend de negocio.
 
---
 
## Stack (no negociable)
 
FastAPI · SQLAlchemy 2.0 async · Alembic · Pydantic v2 · PyJWT · bcrypt (passlib, fijado
`bcrypt>=4.0.1,<4.1`) · PostgreSQL · Poetry.
 
Cloudinary y Resend van en Parte 3 — en esta parte dejar los **ports ya definidos**
(`StorageService`, `EmailSender`) y adapters stub que no rompan los tests.
 
> ⚠️ Consultar documentación oficial ante cualquier duda de API (SQLAlchemy 2.0 async,
> Alembic, Pydantic v2, PostgreSQL). No asumir de memoria.
 
---
 
## Arquitectura respetar estrictamente la implementacion actual que es hexagonal modular

```
 
**Regla de capa (inamovible):**
- `domain/` — puro: cero imports de SQLAlchemy, FastAPI o Pydantic
- `application/` — use cases que dependen solo de ports (interfaces), nunca de adapters
- `infrastructure/` — todo lo concreto (SQLAlchemy, FastAPI, adapters externos)
Cada módulo nuevo sigue exactamente la misma estructura que `usuarios/` (patrón ya
establecido en Parte 1).
 
---
 
## Módulos a construir en esta parte
 
### 1. `catalogo/` (completar desde stub)
 
**Entidades de dominio:**
- `Categoria` — árbol jerárquico (parent_id self-reference), campos: nombre, slug, descripción, imagen_url, orden, activa
- `Marca` — nombre, slug, logo_url, activa
- `Producto` — SKU, nombre, slug, descripción, descripción_corta, tipo (simple/variable/servicio), activo, destacado, peso, dimensiones, metadatos_seo. Referencia a categoría y marca.
- `ProductoVariante` — SKU variante, atributos JSON ({"Tamaño":"50ml"}), activa. Hija de Producto.
- `ProductoImagen` — url, orden, es_principal, alt_text. Hija de Producto.
- `ProductoRelacion` — tipo (combina_con/similar/accesorio), orden. Many-to-many entre productos.
- `Etiqueta` — nombre, slug. Many-to-many con productos vía `ProductoEtiqueta`.
**Reglas de negocio del catálogo:**
- Un producto puede tener tipo `simple` (sin variantes) o `variable` (con variantes). Para tipo `simple`, el inventario y precio se asocian directo al producto (`variante_id = null`). Para `variable`, cada variante tiene su propio inventario y precio.
- El slug debe ser único por tenant. Se genera automáticamente desde el nombre si no se provee (slugify), pero el dominio debe validar unicidad.
- Soft delete: un producto se desactiva (`activo = false`), nunca se elimina de la DB.
- Un producto desactivado no aparece en el e-commerce pero sí en el CRM/backoffice.
- Las imágenes tienen orden: `es_principal = true` en exactamente una imagen por producto (la primera si no se especifica).
- Las relaciones entre productos son simétricas solo si el admin las define así — el sistema no las crea automáticamente en ambas direcciones.
**Use cases del catálogo:**
- `CrearProducto`, `EditarProducto`, `DesactivarProducto`, `ObtenerProducto`, `ListarProductos` (con filtros: categoría, etiqueta, tipo_piel, en_stock, destacado, búsqueda full-text)
- `AgregarImagen`, `ReordenarImagenes`, `EliminarImagen`
- `AgregarVariante`, `EditarVariante`, `DesactivarVariante`
- `AgregarRelacion`, `EliminarRelacion`, `ObtenerRecomendaciones` (devuelve productos relacionados de tipo `combina_con`)
- `CrearCategoria`, `EditarCategoria`, `ListarCategorias` (árbol)
- `CrearMarca`, `ListarMarcas`
- `AgregarEtiqueta`, `EliminarEtiqueta`, `ListarEtiquetas`
**Búsqueda full-text:**
Implementar con `tsvector`/`tsquery` de PostgreSQL para el MVP. El campo de búsqueda combina nombre + descripción + etiquetas. Crear índice GIN en la migración.
 
**Endpoints REST:**
```
GET    /catalogo/productos              (público, filtra activos; profesional/público ve precio de su lista)
GET    /catalogo/productos/{slug}       (público)
POST   /catalogo/productos              (require_admin o require_staff)
PUT    /catalogo/productos/{id}         (require_admin o require_staff)
PATCH  /catalogo/productos/{id}/toggle  (require_admin)
POST   /catalogo/productos/{id}/imagenes
DELETE /catalogo/productos/{id}/imagenes/{imagen_id}
POST   /catalogo/productos/{id}/variantes
PUT    /catalogo/productos/{id}/variantes/{variante_id}
POST   /catalogo/productos/{id}/relaciones
DELETE /catalogo/productos/{id}/relaciones/{relacion_id}
GET    /catalogo/productos/{id}/recomendaciones
GET    /catalogo/categorias             (público, árbol completo)
POST   /catalogo/categorias             (require_admin)
GET    /catalogo/marcas                 (público)
POST   /catalogo/marcas                 (require_admin)
GET    /catalogo/etiquetas              (público)
```
 
---
 
### 2. `precios/`
 
**Entidades de dominio:**
- `ListaDePrecios` — nombre, es_default, moneda (default BOB), activa
- `Precio` — asociado a producto + variante (nullable) + lista. Campos: precio, precio_comparacion (para mostrar tachado), activo, valido_desde, valido_hasta
**Strategy Pattern de precios (OBLIGATORIO):**
Implementar `PrecioStrategy` como interfaz en `shared/domain/ports/` con dos implementaciones concretas en `precios/infrastructure/`:
- `PrecioPublicoStrategy` — resuelve el precio de la lista marcada como `es_default`
- `PrecioProfesionalStrategy` — resuelve el precio de la lista asignada al cliente en `cliente_listas_precios`
La estrategia correcta se selecciona según el tipo de usuario/cliente autenticado:
- Usuario no autenticado o tipo `publico` → `PrecioPublicoStrategy`
- Usuario tipo `profesional` → `PrecioProfesionalStrategy`
El catálogo y el carrito siempre obtienen precios a través de la estrategia, nunca leyendo la tabla `precios` directamente.
 
**Reglas de negocio de precios:**
- Solo puede haber una lista `es_default = true` por tenant a la vez (invariante de dominio).
- Un precio con `valido_hasta` pasado se ignora (precio expirado).
- Si un producto no tiene precio en la lista del cliente, fallback a la lista default.
- El precio de un `pedido_item` se guarda como snapshot al momento de la venta — si el precio cambia después, el historial no se altera.
**Use cases:**
- `CrearListaDePrecios`, `EditarListaDePrecios`, `ListarListasDePrecios`
- `SetPrecio` (crea o actualiza el precio de un producto/variante en una lista)
- `ObtenerPrecioParaCliente` (recibe producto + cliente o tipo, devuelve precio correcto aplicando la estrategia)
**Endpoints REST:**
```
GET    /precios/listas                  (require_staff)
POST   /precios/listas                  (require_admin)
PUT    /precios/listas/{id}             (require_admin)
POST   /precios/productos/{producto_id} (require_admin o require_staff)  ← set precio
GET    /precios/productos/{producto_id} (require_staff)  ← ver todos los precios de un producto
```
 
---
 
### 3. `inventario/`
 
**Entidades de dominio:**
- `Inventario` — stock_actual, stock_reservado, stock_minimo (umbral de alerta), stock_maximo. Asociado a producto + variante (nullable) + almacén.
- `MovimientoInventario` — **append-only, nunca se edita ni elimina**. Campos: tipo (entrada/salida/ajuste/reserva/liberacion), cantidad, stock_anterior, stock_nuevo, referencia_tipo (pedido/venta/ajuste_manual/importacion), referencia_id, motivo, usuario_id, creado_en.
**Reglas de negocio de inventario:**
- `stock_actual` nunca puede ser negativo. Si un ajuste o venta lo dejara negativo, lanzar `StockInsuficienteError` (excepción de dominio).
- `stock_reservado` se incrementa cuando se crea un pedido y se descuenta cuando se confirma o cancela.
- `stock_disponible = stock_actual - stock_reservado` es el stock real disponible para nuevas ventas.
- Todo cambio de stock genera un `MovimientoInventario` en la misma transacción (Unit of Work). Si el movimiento no se registra, el cambio de stock no ocurre.
- Las alertas de stock bajo se disparan cuando `stock_actual <= stock_minimo` después de un movimiento de salida o ajuste.
**Use cases:**
- `AjustarStock` (incremento o decremento manual con motivo — genera movimiento de tipo `ajuste`)
- `ReservarStock` (al crear pedido — genera movimiento de tipo `reserva`)
- `LiberarReserva` (al cancelar pedido — genera movimiento de tipo `liberacion`)
- `ConfirmarSalidaStock` (al confirmar venta — genera movimiento de tipo `salida`, decrementa `stock_actual` y `stock_reservado`)
- `RegistrarEntrada` (recepción de mercadería — genera movimiento de tipo `entrada`)
- `ObtenerStock` (stock actual de un producto/variante por almacén)
- `ListarMovimientos` (historial de movimientos con filtros: producto, tipo, fecha)
- `ProductosConStockBajo` (lista de productos bajo el umbral)
**Endpoints REST:**
```
GET    /inventario/productos/{producto_id}           (require_staff)
POST   /inventario/productos/{producto_id}/ajuste    (require_staff)
POST   /inventario/productos/{producto_id}/entrada   (require_staff)
GET    /inventario/productos/{producto_id}/movimientos (require_staff)
GET    /inventario/alertas                            (require_staff) ← stock bajo
```
 
---
 
### 4. `crm/`
 
**Entidades de dominio:**
- `Cliente` — código_cliente (ej: CLI-00001, generado automáticamente), tipo (publico/profesional/empresa), nombre, apellido, razón_social, email, teléfono, whatsapp, nit_ci, profesión, título, activo, notas, origen (web/presencial/importacion/agente)
- `ClienteDireccion` — nombre (Casa/Trabajo), dirección_completa, ciudad, es_principal
- `ClienteContacto` — para cuentas empresa con múltiples contactos: nombre, cargo, email, teléfono, es_principal
- `Segmento` — nombre, descripción, reglas JSON (para segmentación automática futura)
**Reglas de negocio del CRM:**
- El `codigo_cliente` se genera automáticamente con el formato `CLI-{NNNNN}` (5 dígitos con ceros, autoincremental por tenant). El dominio es responsable de esta regla — la infraestructura provee el siguiente número disponible vía el repositorio.
- Un cliente de tipo `empresa` puede tener múltiples contactos; uno debe ser `es_principal = true`.
- Un cliente puede tener múltiples direcciones; una debe ser `es_principal = true`.
- El tipo `profesional` habilita acceso a `PrecioProfesionalStrategy`. La activación es automática (sin revisión manual en MVP).
- Un cliente puede existir en el CRM sin tener `CuentaClienteWeb` (compra presencial). La relación con cuentas web se resuelve en Parte 3.
- La importación desde Excel crea clientes con `origen = importacion` y genera código automático para cada uno. Si un email ya existe en el tenant, se actualiza el registro existente en lugar de duplicar.
**Use cases:**
- `CrearCliente`, `EditarCliente`, `DesactivarCliente`, `ObtenerCliente`, `ListarClientes` (filtros: tipo, segmento, origen, búsqueda por nombre/código/email)
- `AgregarDireccion`, `EditarDireccion`, `EliminarDireccion`
- `AgregarContacto`, `EditarContacto`, `EliminarContacto`
- `AsignarListaDePrecios` (asociar cliente a una lista de precios específica)
- `CrearSegmento`, `AsignarClienteASegmento`, `ListarSegmentos`
- `ImportarClientesDesdeExcel` (parsear .xlsx, validar, crear/actualizar, devolver reporte: OK/fallidos)
**Endpoints REST:**
```
GET    /crm/clientes                    (require_staff)
POST   /crm/clientes                    (require_staff)
GET    /crm/clientes/{id}               (require_staff)
PUT    /crm/clientes/{id}               (require_staff)
PATCH  /crm/clientes/{id}/toggle        (require_admin)
GET    /crm/clientes/{id}/pedidos       (require_staff) ← historial de pedidos del cliente
POST   /crm/clientes/{id}/direcciones   (require_staff)
PUT    /crm/clientes/{id}/direcciones/{dir_id} (require_staff)
DELETE /crm/clientes/{id}/direcciones/{dir_id} (require_staff)
POST   /crm/clientes/{id}/contactos     (require_staff)
POST   /crm/clientes/{id}/lista-precios (require_admin)
POST   /crm/clientes/importar-excel     (require_admin)
GET    /crm/segmentos                   (require_staff)
POST   /crm/segmentos                   (require_admin)
POST   /crm/segmentos/{id}/clientes     (require_staff) ← asignar cliente
```
 
---
 
### 5. `pedidos/`
 
**Entidades de dominio:**
- `Pedido` — número_pedido (PED-{YYYY}-{NNNNN}, generado automáticamente), cliente_id, sucursal_id, canal (ecommerce/presencial/whatsapp/pos/kiosko/agente), estado, lista_precios_id, subtotal, descuento_total, total, moneda, notas_cliente, notas_internas, usuario_vendedor_id
- `PedidoItem` — producto_id, variante_id, nombre_snapshot, precio_snapshot, cantidad, descuento, subtotal
- `PedidoEstadoHistorial` — estado_anterior, estado_nuevo, usuario_id, notas, creado_en
**Estados del pedido (máquina de estados):**
```
borrador → nuevo → en_coordinacion → confirmado → en_preparacion → enviado → entregado
                                   ↘ cancelado (desde cualquier estado antes de confirmado)
```
Las transiciones válidas deben validarse en el dominio. Un pedido `confirmado` no puede volver a `en_coordinacion` sin permiso de administrador.
 
**Reglas de negocio de pedidos:**
- El `numero_pedido` se genera automáticamente: `PED-{AÑO}-{NNNNN}` (autoincremental por tenant por año).
- Al **crear un pedido**, se reserva el stock de cada item (`ReservarStock`).
- Si no hay stock suficiente para algún item al crear el pedido, lanzar `StockInsuficienteError` con detalle del producto.
- Los `PedidoItem` guardan `nombre_snapshot` y `precio_snapshot` al momento de la creación — inmutables después.
- El `precio_snapshot` se obtiene aplicando la estrategia de precios del cliente (Strategy Pattern).
- El `total` del pedido = suma de subtotales de items - descuento_total. Se calcula en el dominio, no en la DB.
**Operación crítica — Confirmar Venta (Unit of Work OBLIGATORIO):**
 
Esta es la operación más importante del sistema. En una sola transacción atómica se debe:
1. Cambiar el estado del pedido a `confirmado`
2. Registrar el cambio en `pedido_estados_historial`
3. Para cada item: ejecutar `ConfirmarSalidaStock` (decrementa `stock_actual`, decrementa `stock_reservado`, registra `MovimientoInventario` de tipo `salida`)
4. Si cualquier paso falla → rollback completo. El pedido queda en su estado anterior, el stock no se modifica.
Si se intenta confirmar un pedido que ya fue confirmado, lanzar `PedidoYaConfirmadoError`.
 
**Cancelar pedido:**
1. Cambiar estado a `cancelado`
2. Registrar en historial
3. Para cada item: `LiberarReserva` (libera el stock reservado, genera movimiento de tipo `liberacion`)
Todo en una transacción (UoW).
**Builder de mensaje WhatsApp (OBLIGATORIO):**
Implementar `WhatsAppMensajeBuilder` en `pedidos/domain/` como Builder Pattern. Construye el mensaje de texto con el resumen del pedido a partir de una entidad `Pedido` + sus items + datos del cliente. El mensaje debe incluir:
```
*PIEL RADIANTE BO — Nuevo Pedido*
Pedido: PED-2025-00001
Cliente: [nombre completo]
Tipo: [Profesional / Público]
 
Productos:
- [nombre] x[cantidad] — Bs. [precio]
- ...
 
Subtotal: Bs. XXX
Descuento: Bs. XXX
*TOTAL: Bs. XXX*
 
Notas: [notas_cliente si existen]
```
El Builder genera la URL `wa.me/{numero}?text={mensaje_urlencodeado}`. El número de WhatsApp del vendedor se obtiene de `ecommerce_config.whatsapp_numero`.
 
**Ventas presenciales:**
Un `Pedido` con `canal = presencial` creado directamente en estado `confirmado` (sin pasar por `nuevo` ni `en_coordinacion`). El staff ingresa el cliente (existente o nuevo), los productos, cantidades y el monto total ya acordado. Al guardar, se ejecuta directamente la lógica de Confirmar Venta (UoW).
 
**Use cases:**
- `CrearPedido` (Factory para construir el Pedido validando stock, aplicando precios, generando número)
- `CambiarEstadoPedido` (valida transición, registra historial)
- `ConfirmarVenta` (UoW: confirmar estado + descontar stock + historial — el más crítico)
- `CancelarPedido` (UoW: cancelar + liberar reservas + historial)
- `RegistrarVentaPresencial` (crea pedido + confirma directamente en una sola transacción)
- `ObtenerPedido`, `ListarPedidos` (filtros: canal, estado, cliente, fecha, vendedor)
- `GenerarMensajeWhatsApp` (usa el Builder, devuelve la URL wa.me)
- `ReOrdenar` (crea nuevo pedido con los mismos items que uno anterior, validando stock actual)
**Endpoints REST:**
```
GET    /pedidos                          (require_staff) ← bandeja CRM
POST   /pedidos                          (require_staff o cliente_web autenticado)
GET    /pedidos/{id}                     (require_staff o dueño del pedido)
PATCH  /pedidos/{id}/estado              (require_staff)
POST   /pedidos/{id}/confirmar           (require_staff) ← ConfirmarVenta (UoW)
POST   /pedidos/{id}/cancelar            (require_staff o require_admin)
GET    /pedidos/{id}/whatsapp            (require_staff) ← devuelve URL wa.me
POST   /pedidos/presencial               (require_staff) ← RegistrarVentaPresencial
POST   /pedidos/{id}/reordenar           (cliente_web o require_staff)
```
 
---
 
## Migración 0002
 
Crear una nueva migración Alembic `0002_catalogo_precios_inventario_crm_pedidos.py` que agregue:
- Todas las tablas nuevas de los 5 módulos
- Índices únicos compuestos con `tenant_id` (inamovible)
- Índice GIN para full-text search en `productos`
- Políticas RLS para todas las tablas nuevas (mismo patrón que `0001`)
- `FORCE ROW LEVEL SECURITY` en cada tabla nueva
---
 
## Tests requeridos
 
**Unitarios (sin DB) — `tests/unit/`:**
- VOs y reglas de dominio: `test_catalogo_domain.py`, `test_precios_domain.py`, `test_inventario_domain.py`, `test_crm_domain.py`, `test_pedidos_domain.py`
- Strategy de precios: verificar que `PrecioPublicoStrategy` y `PrecioProfesionalStrategy` retornan el precio correcto dado un set de datos
- Máquina de estados de pedido: verificar transiciones válidas e inválidas
- Builder de WhatsApp: verificar que el mensaje generado tiene el formato correcto
- Regla de stock: verificar que `StockInsuficienteError` se lanza cuando corresponde
**De integración (con DB) — `tests/integration/`:**
- `test_confirmar_venta_uow.py` — el test más importante: verifica que al confirmar una venta en una transacción, el estado del pedido cambia Y el stock se descuenta Y el movimiento se registra. Y que si algo falla a mitad, el rollback deja todo como estaba.
- `test_stock_insuficiente.py` — verificar que no se puede crear un pedido con más stock del disponible
- `test_precios_strategy.py` — cliente profesional ve precio profesional, cliente público ve precio público
- `test_rls_pedidos.py` — el pedido de un tenant no es visible desde otro tenant
- `test_catalogo_busqueda.py` — full-text search retorna resultados relevantes
---
 
## Logica de negocio adicional — Piel Radiante BO
 
Estas reglas son específicas del tenant piloto pero deben ser configurables por tenant:
 
- **Tipos de cliente permitidos:** publico, profesional, empresa
- **Categorías del catálogo:** Corporal, Facial, Aparatología (se crean en el seed o en una migración de datos)
- **Listas de precios a crear:** "Precio Público" (default) y "Precio Profesional"
- **Canal de checkout:** el e-commerce no procesa pagos — el flujo termina generando el mensaje de WhatsApp y redirigiendo. El pedido se registra en estado `nuevo` y el vendedor lo mueve manualmente a `confirmado` una vez coordinado por WhatsApp.
- **Whatsapp número:** configurable en `ecommerce_config.whatsapp_numero` por tenant.
- **Activación profesional:** automática al completar el formulario (sin revisión manual en MVP). El campo `cliente.tipo = profesional` es suficiente para activar `PrecioProfesionalStrategy`.
---
 
## Patrones de diseño — checklist de esta parte
 
- ✅ **Repository Pattern** — port en domain, impl SQLAlchemy en infra (para cada módulo nuevo)
- ✅ **Unit of Work** — usar el ya construido en `shared/`. OBLIGATORIO en ConfirmarVenta y CancelarPedido
- ✅ **Strategy Pattern** — `PrecioStrategy` con `PrecioPublicoStrategy` y `PrecioProfesionalStrategy`
- ✅ **Factory Pattern** — `CrearPedido` (valida stock, aplica precios, genera número, construye la entidad)
- ✅ **Builder Pattern** — `WhatsAppMensajeBuilder`
- ⬜ **Facade** — no forzar. Solo si `RegistrarVentaPresencial` o `ConfirmarVenta` justifican simplificar la interfaz hacia afuera
---
 
## Criterio de cierre de la Parte 2
 
La iteración está terminada cuando:
1. Todos los módulos nuevos tienen sus 3 capas (domain/application/infrastructure) completas
2. Migración `0002` corre sin errores (`alembic upgrade head`)
3. Todos los tests unitarios y de integración pasan (incluido `test_confirmar_venta_uow.py`)
4. Los endpoints clave son verificables en Swagger: crear producto, setear precio, crear pedido, confirmar venta, generar URL WhatsApp
5. El plan guardado en `context/plans/plan_parte2.md`
6. El documento de cierre guardado en `context/iterations/iteracion_02.md`
---
 
## Documentación oficial a consultar
 
SQLAlchemy 2.0 async · Alembic async env · Pydantic v2 · FastAPI dependencies ·
PostgreSQL RLS · PostgreSQL full-text search (tsvector/tsquery/GIN) · openpyxl (para importación Excel)