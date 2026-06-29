# Plan de Implementación — Backend WEBBY (Parte 3 de 3, cierre del backend)

## Contexto

Las Partes 1 y 2 dejaron el núcleo (auth multi-tenant + RLS) y el backend de negocio
(catálogo, precios, inventario, CRM, pedidos) con **56 tests verdes** y migración `0002`.
La **Parte 3** cierra el backend siguiendo `context/prompts/spec_tercera_iteracion.md` y el
modelo de datos actualizado `context/dbml_webby_v2.txt` (v0.2). Aporta: (A) el backlog de
calidad pendiente (auditoría en todas las tablas, matriz de roles, activación profesional
manual, limpieza), (B) los adapters externos reales (Cloudinary, Resend), (C) el módulo
`ecommerce` con cuenta de cliente **global** + OAuth2 Google + carritos + checkout público,
(D) las migraciones de módulos futuros (solo estructura), y (E) el endurecimiento para
producción en Neon.

Se respeta estrictamente la arquitectura **hexagonal por módulo** y todos los patrones ya
establecidos. Lo existente no se toca salvo para el backlog de calidad.

> ⚠️ **Consultar SIEMPRE la documentación oficial** antes de cada pieza no trivial:
> authlib (OAuth2 server-side), Cloudinary SDK Python, Resend SDK, asyncpg+SSL (Neon),
> slowapi, SQLAlchemy 2.0 (ORM events para auditoría), PostgreSQL RLS.

## Decisiones confirmadas con el usuario
1. **Entrega por fases con checkpoints** (igual que Parte 2): Fase 1 (Bloque A) → pausa
   para pruebas → Fase 2 (Bloques B+C) → pausa → Fase 3 (Bloques D+E).
2. **Adapters con fallback graceful**: si hay credenciales en `.env`, se usa el adapter real;
   si no, cae a consola/noop. Los tests usan **mocks** (sin llamadas reales). Verificación en
   vivo cuando el usuario cargue las claves.
3. **Migración de estructura completa**: la migración de módulos futuros incluye **todas** las
   tablas restantes del DBML v2 (incluidas `descuentos`, `producto_atributos`,
   `ecommerce_paginas`), como tablas con RLS sin lógica, para no requerir migraciones
   destructivas después.

## Flujo de entregables (obligatorio, según el prompt)
- **Primer paso de la implementación**: guardar este plan en `context/plans/plan_parte3.md`.
- **Último paso**: documento de cierre en `context/iterations/iteracion_03.md`.
- Actualizar `README.md` con la sección de producción (Neon SSL, variables, deploy en Render).

---

## Estrategia de migraciones (una por fase, para checkpoints limpios)
- **`0003`** (Fase 1 / Bloque A): retrofit de columnas de auditoría en **todas** las tablas
  existentes + `listas_de_precios.tipo_cliente`.
- **`0004`** (Fase 2 / Bloques B+C): `password_reset_tokens`, tabla **global**
  `cuentas_clientes_web` (sin `tenant_id` ni RLS), `verificacion_email_tokens`, `carritos`,
  y FK `clientes.cuenta_cliente_id`.
- **`0005`** (Fase 3 / Bloque D): tablas de módulos futuros solo-estructura (`puntos_*`,
  `agente_*`, `descuentos`, `producto_atributos`, `ecommerce_paginas`) + ampliación de
  `ecommerce_config` (dominio/tema/colores/logos/templates/seo) + FK `ecommerce_config.agente_config_id`.

> Nota: el spec nombra "migración 0004" para módulos futuros; se divide en `0004` (ecommerce,
> que Bloque C necesita aplicado para funcionar) y `0005` (solo-estructura) para que cada fase
> tenga su migración autocontenida y reversible. `alembic upgrade head` aplica todas.

Mismo patrón RLS que `0001`/`0002`: `ENABLE` + `FORCE ROW LEVEL SECURITY` + policy
`tenant_isolation` con `current_setting('app.current_tenant', true)`. **Excepción**:
`cuentas_clientes_web` es global → **sin RLS** (su aislamiento se garantiza en los endpoints,
que sólo devuelven la cuenta autenticada).

---

## FASE 1 — BLOQUE A: Backlog de calidad (ALTA) → CHECKPOINT

### A1. Mixin de auditoría (lo más transversal)
- **`src/shared/infrastructure/persistence/base_model.py`**: nuevo `AuditMixin` con
  `creado_por`, `actualizado_por` (uuid FK `usuarios.id`, nullable) y, para tablas con
  soft-delete, `desactivado_en` / `desactivado_por`. `creado_en` / `actualizado_en` ya están
  en `TimestampMixin` (normalizar dónde falten).
- **Poblado automático sin ensuciar cada firma** (clave de diseño): extender el UoW con
  `set_actor(usuario_id)` que escribe `session.info["actor_id"]` (igual que hoy `set_tenant`
  escribe `tenant_id`). Registrar **eventos ORM** SQLAlchemy (`before_insert` → `creado_por`;
  `before_update` → `actualizado_por`) que leen `session.info["actor_id"]` y rellenan las
  columnas si el modelo las tiene. Así no hay que pasar `usuario_id` por toda la lógica de
  dominio. Archivo nuevo: `src/shared/infrastructure/persistence/audit.py` (listener).
- Cada use case de escritura llama `await uow.set_actor(actor_id)` tras `set_tenant`; el
  `actor_id` viene del `Principal` en el router (ya disponible). Para escrituras públicas/web
  el actor es `None` (columnas quedan nulas → válido).
- **Migración `0003`**: `op.add_column` de las columnas de auditoría faltantes en todas las
  tablas de `0001`/`0002` (FK a `usuarios.id ON DELETE SET NULL`). Mecánica y amplia; iterar
  sobre la lista de tablas con un helper, distinguiendo las que tienen soft-delete (`activo`).
- Test: `tests/unit/test_auditoria_mixin.py` (verifica que `creado_por`/`actualizado_por` se
  populan desde `session.info`).

### A2. Activación manual de precio profesional
- Dominio + modelo + migración: `ListaDePrecios.tipo_cliente` (`publico|profesional|null`) en
  [precios/domain/entities.py](src/modules/precios/domain/entities.py),
  [precios/infrastructure/models.py](src/modules/precios/infrastructure/models.py), `0003`.
- **No** implementar activación automática (decisión de diseño). El resolver ya cae a default;
  se mantiene. El seed marca "Precio Profesional" con `tipo_cliente='profesional'`.
- Documentar `POST /crm/clientes/{id}/lista-precios` como el paso de activación manual
  (description en Swagger + nota en el módulo CRM).

### A3. Matriz de roles y autorización
- **`deps.py`**: nueva dependency `require_cliente_web` (rol `cliente_web`). Mantener
  `require_admin`/`require_staff`.
- Alinear cada router con la matriz del spec: acciones que **vendedor NO** puede hacer pasan a
  `require_admin` (eliminar/desactivar producto, importar Excel, desactivar cliente, **cancelar**
  pedido, gestión de usuarios/roles, config de tenant/listas). Revisar routers de catalogo, crm,
  pedidos, precios.
- Endpoint nuevo `PUT /usuarios/{id}/roles` (admin): use case `AsignarRolUseCase` +
  método de repo en [usuarios/infrastructure/repositories.py](src/modules/usuarios/infrastructure/repositories.py).

### A4. Limpieza y normalización
- **`scripts/seed.py`**: opción `--clean` que borra datos de prueba antes de re-sembrar.
- **Normalizar forma de error JSON**: unificar a `{"detail": {"code": "...", "message": "..."}}`
  en [errors.py](src/shared/infrastructure/api/errors.py) (DomainError + IntegrityError) y en los
  `HTTPException` manuales de [deps.py](src/shared/infrastructure/api/deps.py). Revisar
  convención `204` vs cuerpo y aplicarla consistentemente.

**Verificación Fase 1**: `alembic upgrade head` (0003) + `pytest` verde + smoke de auditoría y
roles en Swagger. **Pausa para pruebas del usuario.**

---

## FASE 2 — BLOQUES B + C: Adapters reales + módulo ecommerce → CHECKPOINT

### B1. Adapter Cloudinary (graceful)
- `src/shared/infrastructure/storage/cloudinary_adapter.py`: `CloudinaryStorageAdapter`
  (port `StorageService`). `folder = webby/{tenant_slug}/productos`, `resource_type=image`,
  formato `webp`. Lanza `StorageError` (nueva en `shared/domain/exceptions.py`, mapeada a 502).
- Factory `get_storage_service()` en `deps.py`: Cloudinary si hay creds, si no `NoopStorageService`.
- Conectar en `POST /catalogo/productos/{id}/imagenes`: cambiar a **multipart** (`UploadFile`),
  subir a Cloudinary y guardar la URL pública (cambio de contrato JSON→archivo; se documenta).
- `settings.py` + `.env.example`: `CLOUDINARY_CLOUD_NAME/API_KEY/API_SECRET`. `pyproject`: `cloudinary`.
- Test `test_cloudinary_adapter.py` (mock del SDK).

### B2. Adapter Resend (graceful) + recuperación de contraseña (staff)
- `src/shared/infrastructure/email/resend_adapter.py`: `ResendEmailAdapter` (port `EmailSender`).
  Factory en `deps.py`: Resend si hay key, si no `ConsoleEmailSender`.
- `settings.py` + `.env.example`: `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `FRONTEND_URL`. `pyproject`: `resend`.
- **Tabla `password_reset_tokens`** (migración `0004`): id, tenant_id, usuario_id, token_hash,
  expira_en, usado. Endpoints `POST /auth/forgot-password` y `POST /auth/reset-password` +
  use cases en usuarios. Email con enlace `{FRONTEND_URL}/reset-password?token=...`.
- Test `test_resend_adapter.py` (mock) + `test_password_reset.py`.

### C. Módulo `ecommerce/` (checkout público)
Nuevo módulo `src/modules/ecommerce/{domain,application,infrastructure}` + router + repos en UoW.
- **Migración `0004`**: `cuentas_clientes_web` (**global, sin RLS**, único en `email`),
  `carritos` (con `tenant_id` + RLS), `verificacion_email_tokens`, FK `clientes.cuenta_cliente_id`.
- **Dominio**: `CuentaClienteWeb` (global: email, password_hash nullable si OAuth, verificado,
  proveedor_oauth, oauth_id, tipo_declarado, datos_profesionales) y `Carrito` (+ `CarritoItem`
  value object en JSONB). `Cliente` suma `cuenta_cliente_id`.
- **Repos**: `CuentaClienteWebRepositorySQLAlchemy` (sin filtro de tenant — tabla global) y
  `CarritoRepositorySQLAlchemy` (tenant-scoped), ambos agregados al UoW.
- **Auth cliente_web** (clave de diseño): el JWT lleva `sub=cuenta_id`, `rol=cliente_web` y
  **sin `tenant_id`**; el tenant de cada operación se resuelve por header `X-Tenant-Slug`
  (consistente con los endpoints públicos ya existentes vía `get_tenant_id_publico`). Extender
  `JWTTokenService`/claims para soportar token de cuenta global (tenant_id opcional) y agregar
  `get_current_cliente_web` + `require_cliente_web` en `deps.py`.
- **Use cases**: `RegistrarCuentaGlobal`, `RegistrarClientePublico/Profesional`,
  `LoginClienteWeb`, `VerificarEmail`, `RecuperarPasswordClienteWeb`, `ObtenerPerfilCliente`,
  `EditarPerfilCliente`, `VincularClienteATenant` (crea el `Cliente` del tenant en el primer
  checkout/login con `origen=web`). Carrito: `ObtenerCarrito`, `AgregarItem` (valida
  `stock_disponible`), `ActualizarCantidad`, `EliminarItem`, `VaciarCarrito`,
  `FusionarCarritoAnonimo`, `CheckoutCarrito` → reusa **`CrearPedidoUseCase`** con
  `canal=ecommerce`, vincula la cuenta al tenant, devuelve pedido + URL WhatsApp y dispara el
  **email de nuevo pedido** al staff (reusando el contenido del `WhatsAppMensajeBuilder`).
- **OAuth2 Google (authlib, server-side)**: `GET /ecommerce/auth/google` (redirect, scope
  `email profile`) y `GET /ecommerce/auth/google/callback` (intercambia `code`, obtiene
  email/nombre; si existe la cuenta → login, si no → crea `CuentaClienteWeb` con
  `proveedor_oauth=google`, `verificado=true`). El `tenant_slug` viaja en el `state`.
  Graceful: sin creds Google, los endpoints responden 503 claro. `settings`+`.env.example`:
  `GOOGLE_CLIENT_ID/SECRET/REDIRECT_URI`.
- **Endpoints** (según spec): `/ecommerce/auth/{register/public,register/professional,login,
  refresh,verify-email,forgot-password,reset-password,google,google/callback}`, `/ecommerce/me`
  (GET/PUT), `/ecommerce/me/pedidos`, `/ecommerce/carrito` (GET/DELETE),
  `/ecommerce/carrito/items` (POST/PUT/DELETE), `/ecommerce/carrito/checkout`.
- Registrar `ecommerce_router` en `main.py`.
- Tests: `test_ecommerce_domain.py`, `test_oauth_flow.py` (mock callback),
  `test_registro_cliente_web.py`, `test_checkout_flow.py`, `test_rls_ecommerce.py`
  (misma cuenta global con clientes en dos tenants sin cruce de datos).

**Verificación Fase 2**: `alembic upgrade head` (0004) + `pytest` verde + flujo en Swagger
(registro web → verificación → login → agregar al carrito → checkout → pedido `ecommerce` +
URL WhatsApp; subir imagen a producto → URL del storage). **Pausa para pruebas del usuario.**

---

## FASE 3 — BLOQUES D + E: Migraciones futuras + endurecimiento Neon

### D. Migración `0005` (solo estructura) + entidades de dominio mínimas
- Tablas con RLS (mismo patrón): `puntos_config` (seed con `activo=false`), `puntos_cliente`,
  `puntos_movimientos`, `agente_config`, `agente_conversaciones`, `agente_mensajes`,
  `descuentos`, `producto_atributos`, `ecommerce_paginas`. Ampliar `ecommerce_config` con las
  columnas del DBML v2 (dominio_custom, tema, colores, logo_url, banner_url,
  whatsapp_mensaje_consulta_template, metadatos_seo) + FK `agente_config_id`.
- Entidades de dominio mínimas (solo campos, sin use cases ni endpoints) en módulos nuevos
  `src/modules/puntos/domain/` y `src/modules/agente/domain/` (y modelos SQLAlchemy para que
  el agente externo pueda leer/escribir vía API a futuro sin cambios de esquema).

### E. Endurecimiento para producción (Neon)
- **E1**: confirmar que `set_config('app.current_tenant', v, true)` (transaccional) funciona con
  asyncpg en modo transacción (pgbouncer de Neon). Documentar en README; nota/test de humo.
- **E2**: `.env.example` completo con todas las variables de producción (DATABASE_URL con
  `?ssl=require`, JWT_*, CLOUDINARY_*, RESEND_*, FRONTEND_URL, GOOGLE_*, ENVIRONMENT,
  ALLOWED_ORIGINS).
- **E3** en `main.py` (modo `ENVIRONMENT=production`): deshabilitar `/docs` y `/redoc`; CORS con
  lista blanca desde `ALLOWED_ORIGINS`; **rate limiting** en endpoints de auth con `slowapi`
  (5 logins/IP/min). `pyproject`: `slowapi`. `settings`: `allowed_origins`.

**Verificación Fase 3**: `alembic upgrade head` (0005) + `pytest` verde + smoke de prod
(arranque con `ENVIRONMENT=production`: docs ocultas, CORS restringido, rate limit en login).

---

## Dependencias nuevas (pyproject)
`cloudinary`, `resend`, `slowapi`. (Ya presentes: `authlib`, `httpx`, `python-multipart`, `openpyxl`.)

## Wiring transversal (recordatorios)
- Extender `SqlAlchemyUnitOfWork.__aenter__` con los repos nuevos (cuentas_clientes_web,
  carritos, tokens) + método `set_actor`.
- Agregar providers en `deps.py` (storage/email factories, use cases de ecommerce/auth web,
  `require_cliente_web`).
- Mapear nuevas excepciones: `StorageError`→502; errores de token (inválido/expirado/usado)→400/410.
- Registrar el listener de auditoría una vez (en `database.py` o al crear el engine/sessionmaker).

## Verificación end-to-end (criterio de cierre del backend)
1. `poetry run alembic upgrade head` (0003→0004→0005) sin errores y `poetry run python -m scripts.seed`.
2. `poetry run pytest` → todo verde (mocks para servicios externos; sin llamadas reales).
3. Swagger: registro cliente web → verify-email → login → carrito → checkout → pedido
   `ecommerce` + URL WhatsApp; staff forgot-password → reset → login; admin sube imagen → URL.
4. `.env.example` documentado; README con instrucciones de producción (Neon SSL, variables, Render).
5. `context/plans/plan_parte3.md` (antes de codear) y `context/iterations/iteracion_03.md` (al cerrar).

## Patrones aplicados
Repository · Unit of Work (checkout, confirmar venta) · Strategy (precios) · Factory
(CrearPedido reusado en checkout) · Builder (WhatsApp, reusado en email) · Adapter
(Cloudinary/Resend reales con fallback) · ORM events (auditoría automática).

## Fuera de alcance (post-MVP, según spec)
POS completo · cliente_fiel automático por umbral · dashboards/reportes · segmentación
automática · secuencias/advisory-locks para códigos · lógica del agente IA · canje de puntos ·
editor CMS (las tablas quedan listas en esta parte).
