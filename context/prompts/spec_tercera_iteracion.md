# PROMPT — Backend WEBBY · Parte 3 de 3 (cierre del backend)
 
## Carpetas de contexto
 
Antes de arrancar, leer todo el contenido de `context/` para entender el estado
actual del proyecto:
 
- `context/` — documentación base del proyecto (requerimientos y modelo de datos)
- `context/plans/` — guardá aquí el plan detallado de esta iteración **antes** de escribir código, osea el plan que generaremos ahora. Y así en cada iteración.
- `context/iterations/` — guardá aquí el documento final de lo construido **al terminar** esta iteración, sería la documentación de desarrollo de lo que se hizo.
- `context/prompts/` — aquí se guardan los **prompts antes de cada iteración**. En esta iteración tendrías que tomar el `spec_tercera_iteracion` y así progresivamente.
**Flujo obligatorio:**
1. Leer todo el contenido de `context/` para entender el estado actual
2. Leer el prompt indicado en `context/prompts/` para generar el plan de desarrollo/implementación
3. Generar el plan de implementación → guardarlo en `context/plans/plan_parte3.md`
4. Implementar siguiendo el plan
5. Al terminar, generar el documento de cierre → guardarlo en `context/iterations/iteracion_03.md`
---
 
## Estado actual del proyecto
 
**Parte 1** — bases hexagonales: config, shared, `tenants`, `usuarios`, auth JWT,
RLS completo. 21 tests verdes.
 
**Parte 2** — backend de negocio: `organizacion`, `catalogo` (FTS, variantes,
relaciones), `precios` (Strategy), `inventario` (append-only, UoW), `crm` (código
cliente, import Excel), `pedidos` (máquina de estados, Factory, UoW ConfirmarVenta,
Builder WhatsApp, venta presencial). 56 tests verdes. 50 endpoints.
 
**Parte 3 (esta ejecución)** — cierra el backend con los adapters externos reales,
el flujo de checkout público (clientes web), los items pendientes del backlog de
calidad, y deja las migraciones de módulos futuros listas.
 
---
 
## Stack (no negociable)
 
FastAPI · SQLAlchemy 2.0 async · Alembic · Pydantic v2 · PyJWT · bcrypt (passlib,
fijado `bcrypt>=4.0.1,<4.1`) · PostgreSQL · Poetry · **Cloudinary** (adapter real) ·
**Resend** (adapter real) · **authlib** (OAuth2 Google) · openpyxl.
 
> ⚠️ Consultar documentación oficial ante cualquier duda de API. No asumir de
> memoria, especialmente en authlib (flujo OAuth2 server-side), Resend SDK,
> Cloudinary SDK Python, y asyncpg SSL con Neon.
 
---
 
## Arquitectura (respetar estrictamente)
 
Mismo patrón que Partes 1 y 2. Módulos nuevos en `src/modules/`. Lo que ya existe
no se toca salvo para corregir los items del backlog.
 
```
src/
  modules/
    ecommerce/     ← nuevo (cuentas_clientes_web, carritos, config storefront)
    puntos/        ← solo migración + entidades domain, sin lógica (futuro)
    agente/        ← solo migración + entidades domain, sin lógica (futuro)
  shared/
    infrastructure/
      storage/cloudinary_adapter.py   ← adapter real (reemplaza no-op de Parte 2)
      email/resend_adapter.py         ← adapter real (reemplaza stub de Parte 2)
```
 
---
 
## BLOQUE A — Backlog de calidad (prioridad ALTA, hacer primero)
 
Estos items vienen del backlog de la Parte 2 y son prerequisitos para que el
backend esté listo para producción.
 
### A1. Mixin de auditoría (ALTA)
 
Agregar a **todas** las tablas existentes y nuevas:
- `creado_en` (timestamp, not null, default now) — ya existe en algunos modelos, normalizar
- `creado_por` (uuid, FK a `usuarios.id`, nullable — nullable para registros de seed/sistema)
- `actualizado_en` (timestamp, nullable, se setea en cada UPDATE)
- `actualizado_por` (uuid, FK a `usuarios.id`, nullable)
- `desactivado_en` (timestamp, nullable — solo tablas con soft-delete)
- `desactivado_por` (uuid, FK a `usuarios.id`, nullable — solo tablas con soft-delete)
Implementar como mixin en `shared/infrastructure/persistence/base_model.py`.
Pasar el `usuario_id` del `Principal` autenticado a todos los use cases de escritura
que aún no lo reciben. Migración `0003` que agrega las columnas faltantes a todas
las tablas.
 
### A2. Activación manual de precio profesional (ALTA)
 
La activación del precio profesional es **manual por decisión de diseño**: no existe
aún un mecanismo confiable para verificar automáticamente si un cliente es
realmente profesional sin revisión humana.
 
Flujo correcto:
- El cliente se registra declarando su tipo (`publico` o `profesional`) y sus datos
  profesionales (título, CI, profesión).
- El admin del tenant revisa los datos y ejecuta `AsignarListaDePrecios` manualmente
  desde el CRM para activar el precio profesional.
- Hasta que el admin active la lista, el cliente profesional recibe precio público.
Para soportar esto, `ListaDePrecios` necesita un campo `tipo_cliente`
(publico/profesional/null) que permita al admin identificar qué lista asignar.
El endpoint `POST /crm/clientes/{id}/lista-precios` ya existe — documentarlo
claramente como el paso de activación manual en Swagger y en el README del CRM.
 
**No implementar activación automática.** El campo `cliente.tipo = profesional`
solo registra la declaración del cliente, no activa precios hasta revisión del admin.
 
### A3. Matriz de roles y autorización (ALTA)
 
Definir y verificar la matriz completa `rol × endpoint`:
 
| Endpoint / Acción | admin | vendedor | cliente_web |
|---|---|---|---|
| CRUD productos/catálogo | ✅ | ✅ leer, crear, editar — ❌ eliminar/desactivar | ❌ |
| Ajuste de stock | ✅ | ✅ | ❌ |
| Ver movimientos inventario | ✅ | ✅ | ❌ |
| CRUD clientes | ✅ | ✅ crear/editar — ❌ desactivar | ❌ |
| Importar Excel | ✅ | ❌ | ❌ |
| Crear/ver pedidos | ✅ | ✅ | ✅ solo propios |
| Confirmar/cancelar pedido | ✅ | ✅ confirmar — ❌ cancelar (solo admin) | ❌ |
| Gestión de usuarios CRM | ✅ | ❌ | ❌ |
| Config tenant/listas precios | ✅ | ❌ | ❌ |
| Ver reportes/dashboard | ✅ | ✅ | ❌ |
 
Agregar dependency `require_cliente_web` en `deps.py` para el rol de cliente
autenticado en el e-commerce (separado del staff). Un `cliente_web` autenticado
puede ver/crear sus propios pedidos y su propio perfil, nada más.
 
Endpoint nuevo: `PUT /usuarios/{id}/roles` (solo admin) — asignar/cambiar rol de un
usuario del CRM.
 
### A4. Limpieza y normalización
 
- Limpiar registros de prueba en `webby_dev` (productos con nombre vacío, slugs
  inválidos como `caca`, `producto`). Agregar al script de seed una opción
  `--clean` que elimine datos de prueba antes de re-sembrar.
- Normalizar respuestas: unificar el patrón de errores JSON (todos deben tener
  `{"detail": "mensaje"}` o `{"detail": {"code": "...", "message": "..."}}` — elegir
  uno y aplicarlo en todos los exception handlers).
- Revisar todos los `204 No Content` vs respuestas con cuerpo — definir convención
  y aplicarla consistentemente.
---
 
## BLOQUE B — Adapters externos reales
 
### B1. Adapter Cloudinary (reemplazar no-op)
 
Implementar `CloudinaryStorageAdapter` en `shared/infrastructure/storage/cloudinary_adapter.py`
implementando el port `StorageService` ya definido en Parte 2.
 
**Operaciones requeridas:**
- `upload(file: bytes, filename: str, folder: str) -> str` — sube imagen, retorna URL pública
- `delete(public_id: str) -> None`
- `get_url(public_id: str, transformations: dict = None) -> str`
**Reglas:**
- El `folder` debe incluir el `tenant_slug` para aislar imágenes por tenant:
  `webby/{tenant_slug}/productos/{filename}`
- Siempre subir con `resource_type="image"`, formato `webp` como default para optimización
- En caso de error de Cloudinary, lanzar `StorageError` (excepción de dominio) con el
  mensaje original
- Agregar a `.env.example`: `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`,
  `CLOUDINARY_API_SECRET`
Conectar el adapter en `POST /catalogo/productos/{id}/imagenes` — el endpoint ahora
sí sube la imagen a Cloudinary y guarda la URL pública en `producto_imagenes.url`.
 
### B2. Adapter Resend (reemplazar stub)
 
Implementar `ResendEmailAdapter` en `shared/infrastructure/email/resend_adapter.py`
implementando el port `EmailSender` ya definido en Parte 1.
 
**Emails requeridos en esta parte:**
 
1. **Recuperación de contraseña (staff CRM):**
   - Endpoint: `POST /auth/forgot-password` — recibe `{"email": "...", "tenant_slug": "..."}`
   - Genera token temporal (UUID, expira en 24h), lo guarda hasheado en tabla
     `password_reset_tokens` (nueva: id, tenant_id, usuario_id, token_hash, expira_en, usado)
   - Envía email con enlace `{FRONTEND_URL}/reset-password?token={token_raw}`
   - Endpoint: `POST /auth/reset-password` — valida token, actualiza contraseña,
     marca token como usado
2. **Verificación de email (clientes web):**
   - Al registrarse un cliente web, enviar email con enlace de verificación
   - Endpoint: `GET /ecommerce/auth/verify-email?token={token}` — marca `verificado=true`
3. **Notificación de nuevo pedido (staff):**
   - Al crear un pedido en el e-commerce, enviar email al WhatsApp/email del tenant
     con el resumen del pedido (misma info que el Builder de WhatsApp, formato email)
Agregar a `.env.example`: `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `FRONTEND_URL`.
 
---
 
## BLOQUE C — Módulo `ecommerce/`
 
Este módulo implementa el flujo de checkout público: los clientes finales se
registran una sola vez en Webby y pueden comprar en cualquier tenant.
 
### C1. Modelo de cuenta global (Opción A confirmada)
 
**Arquitectura de identidad:**
 
```
cuentas_clientes_web   ← tabla GLOBAL (sin tenant_id)
    │  una cuenta puede comprar en N tenants
    ▼
clientes (con tenant_id) ← se crea solo cuando hay una compra en ese tenant
```
 
- `CuentaClienteWeb` es una tabla **global sin `tenant_id`**. Un cliente se registra
  una sola vez en Webby y puede comprar en cualquier tienda del SaaS.
- `Cliente` (tabla con `tenant_id`) representa al cliente **dentro de un tenant
  específico**. Se crea la primera vez que ese cliente hace una compra en ese tenant.
- Un tenant **solo ve** los `Cliente` que tienen al menos una compra en su tienda.
  No puede ver ni buscar cuentas globales de otros tenants.
- La relación entre ambas tablas es `cuentas_clientes_web.id → clientes.cuenta_cliente_id`
  (FK nueva en `clientes`).
**RLS especial para `cuentas_clientes_web`:**
Esta es la única tabla sin RLS de tenant porque es global. Sin embargo, los endpoints
que la exponen deben devolver **únicamente** los datos de la propia cuenta autenticada.
Nunca se listan cuentas globales desde el backoffice de un tenant.
 
**Entidades de dominio:**
- `CuentaClienteWeb` (global) — email, password_hash (nullable si OAuth), verificado,
  activo, ultimo_login, proveedor_oauth (google/null), oauth_id
- `Cliente` (por tenant) — agrega campo `cuenta_cliente_id` (FK a `CuentaClienteWeb`,
  nullable — un cliente CRM puede existir sin cuenta web si fue cargado manualmente)
**Tipos de cliente (campo `tipo` en `Cliente`):**
- `publico` — cliente regular, precio público
- `profesional` — profesional del área, precio profesional tras activación manual por admin
- `empresa` — cuenta corporativa con múltiples contactos
- `cliente_fiel` — cliente frecuente de alto valor, premio configurable por tenant
**Cliente fiel — reglas:**
- El admin puede marcar manualmente a un cliente como `cliente_fiel` desde el CRM.
- Un cliente fiel puede recibir beneficios configurables por tenant: lista de precios
  especial, descuentos adicionales, o simplemente el badge visual en el CRM.
- En el MVP el beneficio es una `ListaDePrecios` dedicada (ej: "Precio Cliente Fiel")
  que el admin asigna manualmente igual que el precio profesional.
- Futura automatización: trigger por umbral de compras (ej: más de X pedidos
  confirmados en Y meses) — dejar el campo `reglas_fidelidad jsonb` en `puntos_config`
  para esto, sin implementar la lógica ahora.
**Separación importante en el flujo de registro:**
Al registrarse un cliente web se crea **solo** `CuentaClienteWeb` (global).
El `Cliente` del tenant se crea **en la primera compra** en ese tenant (UoW:
crear pedido → si no existe `Cliente` para ese tenant, crearlo vinculado a la cuenta).
 
Sin embargo, si el cliente quiere ver su perfil en una tienda específica antes de
comprar (ej: para ver sus precios), se puede crear el `Cliente` al hacer login en
esa tienda con el flag `origen=web`.
 
**Use cases:**
- `RegistrarCuentaGlobal` — crea solo `CuentaClienteWeb` (global) + envía email verificación
- `RegistrarClientePublico` — alias que además declara `tipo=publico` en los metadatos de la cuenta
- `RegistrarClienteProfesional` — declara `tipo=profesional` y datos profesionales; el precio profesional se activa manualmente por el admin del tenant
- `LoginClienteWeb` — email/password, retorna JWT con `rol=cliente_web` y `cuenta_id`; el `cliente_id` del tenant se resuelve al hacer checkout
- `VerificarEmail`
- `RecuperarPasswordClienteWeb`
- `ObtenerPerfilCliente` — datos de la cuenta global + historial de pedidos en el tenant actual
- `EditarPerfilCliente` — nombre, teléfono
- `VincularClienteATenant` — crea el registro `Cliente` en un tenant para una cuenta global (se llama automáticamente al hacer el primer checkout en ese tenant)
**Endpoints:**
```
POST   /ecommerce/auth/register/public        (público)
POST   /ecommerce/auth/register/professional  (público)
POST   /ecommerce/auth/login                  (público)
POST   /ecommerce/auth/refresh                (público)
GET    /ecommerce/auth/verify-email           (público)
POST   /ecommerce/auth/forgot-password        (público)
POST   /ecommerce/auth/reset-password         (público)
GET    /ecommerce/me                          (require_cliente_web)
PUT    /ecommerce/me                          (require_cliente_web)
GET    /ecommerce/me/pedidos                  (require_cliente_web)
```
 
### C2. OAuth2 Google (clientes web)
 
Implementar con `authlib` el flujo OAuth2 server-side para clientes web (no para
staff CRM — el staff solo tiene email/password).
 
**Flujo:**
1. `GET /ecommerce/auth/google` → redirect a Google con scope `email profile`
2. `GET /ecommerce/auth/google/callback` → recibe `code`, intercambia por token,
   obtiene email y nombre de Google
3. Si el email ya existe en `cuentas_clientes_web` (global) → login directo
4. Si no existe → crear solo `CuentaClienteWeb` con `proveedor_oauth=google`,
   `verificado=true` (Google ya verificó el email). El `Cliente` del tenant
   se crea en el primer checkout, no en el registro.
El `tenant_slug` debe pasarse en el estado OAuth para saber a qué tenant pertenece
el callback (usar `state` parameter de OAuth2 codificando el slug).
 
Agregar a `.env.example`: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`,
`GOOGLE_REDIRECT_URI`.
 
### C3. Carritos
 
**Entidad de dominio:**
- `Carrito` — cuenta_cliente_id (FK a `cuentas_clientes_web.id`, nullable para anónimos), tenant_id (para aislar carritos por tienda), session_id, items (JSONB)
- `CarritoItem` (value object, vive en el JSONB): producto_id, variante_id,
  nombre_snapshot, precio_snapshot, cantidad
**Reglas:**
- El carrito de un cliente autenticado persiste en DB. El anónimo usa `session_id`
  (cookie). Al hacer login, el carrito anónimo se fusiona con el del cliente.
- Al agregar un item, verificar que el `stock_disponible >= cantidad`. Si no hay stock,
  lanzar `StockInsuficienteError`.
- El precio en el carrito se recalcula al momento de checkout (no al agregar), porque
  puede haber cambiado. El `precio_snapshot` del `PedidoItem` se fija al confirmar.
- Un carrito sin actividad por 30 días puede limpiarse (job futuro, no implementar ahora).
**Use cases:**
- `ObtenerCarrito`, `AgregarItem`, `ActualizarCantidad`, `EliminarItem`,
  `VaciarCarrito`, `FusionarCarritoAnonimo` (al hacer login)
- `CheckoutCarrito` → llama a `CrearPedido` con `canal=ecommerce`, retorna pedido +
  URL de WhatsApp para coordinación
**Endpoints:**
```
GET    /ecommerce/carrito                     (público o require_cliente_web)
POST   /ecommerce/carrito/items               (público o require_cliente_web)
PUT    /ecommerce/carrito/items/{producto_id} (público o require_cliente_web)
DELETE /ecommerce/carrito/items/{producto_id} (público o require_cliente_web)
DELETE /ecommerce/carrito                     (público o require_cliente_web)
POST   /ecommerce/carrito/checkout            (require_cliente_web)
```
 
---
 
## BLOQUE D — Migraciones de módulos futuros (solo estructura)
 
Crear migración `0004` con las tablas de módulos que NO se implementan en esta
parte pero cuya estructura debe quedar en el modelo de datos para no tener que
hacer migraciones destructivas después.
 
**Tablas a migrar sin lógica de negocio:**
 
`cuentas_clientes_web` — tabla global **sin `tenant_id`** ni RLS. Índice único en `email`. FK desde `clientes.cuenta_cliente_id`.
 
`puntos_config`, `puntos_cliente`, `puntos_movimientos` — programa de lealtad.
Solo las tablas + RLS. El seed puede insertar una `puntos_config` con `activo=false`.
 
`agente_config`, `agente_conversaciones`, `agente_mensajes` — interoperabilidad
con el agente de WhatsApp que se desarrolla por separado. Solo tablas + RLS.
`agente_config` ya referenciada desde `ecommerce_config`; dejar el FK preparado.
 
Incluir entidades de dominio mínimas para estas tablas (solo campos, sin use cases
ni endpoints). Esto permite que el agente externo pueda leer/escribir en estas tablas
via la API en el futuro sin cambios de esquema.
 
---
 
## BLOQUE E — Endurecimiento para Neon (producción)
 
### E1. RLS con pooling
 
Neon usa pgbouncer en modo transacción. El `SET LOCAL app.current_tenant` ya se
implementó en Parte 1 de forma transaccional. Verificar que funciona correctamente
con `asyncpg` en modo transacción (no session). Documentar en README.
 
### E2. Variables de entorno de producción
 
Actualizar `.env.example` con todas las variables necesarias para producción:
```
DATABASE_URL=postgresql+asyncpg://...  (Neon con SSL: ?ssl=require)
JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
RESEND_API_KEY=
RESEND_FROM_EMAIL=
FRONTEND_URL=
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=
ENVIRONMENT=production
```
 
### E3. Configuración de producción en FastAPI
 
En `main.py`, en modo `ENVIRONMENT=production`:
- Deshabilitar `/docs` y `/redoc` (o protegerlos con Basic Auth)
- Configurar CORS con lista blanca de dominios (variable de entorno `ALLOWED_ORIGINS`)
- Agregar middleware de rate limiting básico en endpoints de auth
  (ej: `slowapi` — máximo 5 intentos de login por IP por minuto)
---
 
## Tests requeridos
 
**Unitarios — `tests/unit/`:**
- `test_ecommerce_domain.py` — registro cliente web, fusión de carritos, checkout
- `test_oauth_flow.py` — mocks del callback de Google
- `test_auditoria_mixin.py` — verificar que `creado_por`/`actualizado_por` se populan
**De integración — `tests/integration/`:**
- `test_registro_cliente_web.py` — registro público + profesional (verifica que crea
  Cliente + CuentaClienteWeb en una transacción, y que el profesional tiene precio profesional)
- `test_checkout_flow.py` — flujo completo: agregar items al carrito → checkout →
  pedido creado con `canal=ecommerce` → URL WhatsApp generada
- `test_password_reset.py` — solicitar reset → token en DB → resetear → login con nueva
- `test_cloudinary_adapter.py` (con mock de la API de Cloudinary, no llamada real)
- `test_resend_adapter.py` (con mock de Resend)
- `test_rls_ecommerce.py` — una cuenta global no ve pedidos ni carrito de otro tenant; el mismo email registrado puede tener clientes en dos tenants distintos sin que se crucen los datos
---
 
## Criterio de cierre de la Parte 3 (y del backend completo)
 
La iteración está terminada cuando:
 
1. Todos los tests pasan (`poetry run pytest`) — sin contar mocks de servicios externos
2. Migración `0004` aplicada sin errores (`alembic upgrade head`)
3. Flujo completo verificable en Swagger:
   - Registro cliente web → verificación email → login → agregar al carrito →
     checkout → pedido creado → URL WhatsApp generada
   - Staff CRM: forgot-password → email enviado → reset → login
   - Admin: subir imagen a producto → URL de Cloudinary en respuesta
4. Variables de entorno documentadas en `.env.example`
5. README actualizado con instrucciones de producción (Neon SSL, variables, deploy en Render)
6. `context/plans/plan_parte3.md` guardado antes de codear
7. `context/iterations/iteracion_03.md` guardado al terminar
---
 
## Items del backlog que NO van en esta parte (post-MVP)
 
- POS completo: apertura/cierre de caja, sesión de caja, medios de pago, comprobante imprimible
- Cliente fiel automático: trigger por umbral de compras (reglas en `puntos_config.reglas_fidelidad`)
- Dashboard de métricas y reportes descargables (Excel/PDF)
- Segmentación automática de clientes por reglas
- Secuencias de DB o advisory locks para `codigo_cliente`/`numero_pedido` en alta concurrencia
- Agente IA: lógica de conversación (las tablas quedan listas en esta parte)
- Programa de puntos: lógica de canje (las tablas quedan listas en esta parte)
- CMS avanzado: páginas estáticas del storefront (estructura lista, sin editor)
---
 
## Documentación oficial a consultar
 
SQLAlchemy 2.0 async · Alembic · Pydantic v2 · FastAPI · authlib (OAuth2 server-side) ·
PyJWT · Cloudinary Python SDK · Resend Python SDK · asyncpg (SSL con Neon) ·
PostgreSQL RLS · slowapi (rate limiting FastAPI)