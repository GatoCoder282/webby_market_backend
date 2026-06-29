# Iteración 03 — Cierre del backend WEBBY (Parte 3 de 3)

Documenta lo construido en la Parte 3. Sigue `context/prompts/spec_tercera_iteracion.md`
y el modelo `context/dbml_webby_v2.txt`. Plan: `context/plans/plan_parte3.md`.

**Estado final:** 85 tests verdes · migraciones `0003`→`0004`→`0005` aplicadas y
reversibles · backend listo para producción (Neon/Render).

---

## Resumen por bloque

### Bloque A — Backlog de calidad

- **Auditoría en todas las tablas.** `AuditMixin` (`creado_en/_por`, `actualizado_en/_por`)
  + `SoftDeleteMixin` (`desactivado_en/_por`) en
  [base_model.py](../../src/shared/infrastructure/persistence/base_model.py).
  Los `*_por` se poblan **automáticamente** vía un listener `before_flush`
  ([audit.py](../../src/shared/infrastructure/persistence/audit.py)) que lee el actor de
  un `ContextVar` (`current_actor`) seteado por `get_current_principal` y volcado a
  `session.info` por `UoW.set_tenant` — **sin tocar la firma de los use cases**.
  Migración `0003` agrega las columnas a todas las tablas existentes.
  > Decisión: los `*_por` son UUID planos (sin FK formal a `usuarios.id`), por consistencia
  > con el resto del esquema (`movimientos_inventario.usuario_id`) y para no añadir 20+
  > restricciones cruzadas. Integridad a nivel de aplicación.
- **Activación profesional manual.** `listas_de_precios.tipo_cliente`
  (`publico|profesional|null`). El precio profesional **NO** se activa solo: el admin asigna
  la lista con `POST /crm/clientes/{id}/lista-precios`. El seed marca la lista "Precio
  Profesional" con `tipo_cliente='profesional'`.
- **Matriz de roles.** `require_cliente_web` nuevo; acciones sensibles (eliminar/desactivar,
  importar Excel, cancelar pedido, gestión de usuarios/roles, config) → `require_admin`.
  Endpoint `PUT /usuarios/{id}/roles` (admin).
- **Normalización.** Errores JSON unificados a `{"detail": {"code", "message"}}`. Seed con
  `--clean`.

### Bloque B — Adapters externos reales (con fallback graceful)

- **Cloudinary** ([cloudinary_adapter.py](../../src/shared/infrastructure/storage/cloudinary_adapter.py)):
  sube `bytes` (en hilo, `asyncio.to_thread`), formato `webp`, carpeta `webby/{tenant}/productos`,
  lanza `StorageError`→502. El endpoint `POST /catalogo/productos/{id}/imagenes` ahora es
  **multipart** (`UploadFile`). Sin claves → `NoopStorageService`.
- **Resend** ([resend_adapter.py](../../src/shared/infrastructure/email/resend_adapter.py)):
  email transaccional. Sin key → `ConsoleEmailSender` (log).
- **Recuperación de contraseña (staff):** tabla `password_reset_tokens`,
  `POST /auth/forgot-password` + `POST /auth/reset-password` (token hasheado, expira 24h,
  un solo uso, revoca sesiones). Responde 204 siempre (no revela si el email existe).

### Bloque C — Módulo `ecommerce` (checkout público)

- **Cuenta global** `cuentas_clientes_web` (**sin tenant_id ni RLS**): identidad única del
  cliente final. El `Cliente` (con tenant_id) se crea en la primera compra/login en cada
  tienda (`ensure_cliente_para_cuenta`, `clientes.cuenta_cliente_id`).
- **Auth cliente web:** JWT propio (`sub=cuenta_id`, `rol=cliente_web`, **sin tenant**);
  el tenant se resuelve por header `X-Tenant-Slug`. Refresh stateless. Registro
  público/profesional, verificación de email, reset de password (tabla `tokens_cuenta_web`).
- **Carritos** (`carritos`, tenant-scoped, ítems en JSONB): anónimo por `X-Cart-Session` o
  autenticado; fusión del anónimo al login; valida `stock_disponible` al agregar.
- **Checkout:** reusa `CrearPedidoUseCase` (canal `ecommerce`, recalcula precios, reserva
  stock), vincula la cuenta al tenant, vacía el carrito, genera URL de WhatsApp y notifica
  al staff por email.
- **OAuth2 Google** (authlib + `SessionMiddleware`): `GET /ecommerce/auth/google[/callback]`.
  Crea/loguea la cuenta global (verificada). Sin credenciales → **503 graceful**.
- 15 endpoints `/ecommerce/...`.

### Bloque D — Migraciones de módulos futuros (solo estructura)

Migración `0005`: `puntos_*`, `agente_*`, `descuentos`, `producto_atributos`,
`ecommerce_paginas` (todas tenant-scoped + RLS) + ampliación de `ecommerce_config`
(dominio/tema/colores/logos/templates/seo + FK `agente_config_id`). Entidades de dominio
mínimas en `src/modules/puntos` y `src/modules/agente` (solo campos, sin lógica). Seed
inserta `puntos_config` con `activo=false`.
> `agente_mensajes.metadata` se nombró `metadata_json` para evitar el atributo reservado
> `metadata` de SQLAlchemy si en el futuro se mapea a un modelo.

### Bloque E — Endurecimiento para producción (Neon)

- En `ENVIRONMENT=production`: `/docs`+`/redoc`+`/openapi.json` ocultos; CORS con lista
  blanca (`ALLOWED_ORIGINS`); **rate limiting** (slowapi, 5/min por IP) en los logins
  (staff y web). En dev/test el rate limit está desactivado.
- RLS + pooling: `set_config(..., is_local=true)` por transacción → seguro con pgbouncer
  transaccional de Neon. `DATABASE_URL` con `?ssl=require`.
- `.env.example` y README actualizados (variables, Neon SSL, deploy en Render).

---

## Migraciones

| Rev | Contenido |
|-----|-----------|
| `0003` | Columnas de auditoría en todas las tablas + `listas_de_precios.tipo_cliente` |
| `0004` | `password_reset_tokens`, `cuentas_clientes_web` (global), `tokens_cuenta_web`, `carritos`, `clientes.cuenta_cliente_id` |
| `0005` | `puntos_*`, `agente_*`, `descuentos`, `producto_atributos`, `ecommerce_paginas` + ampliación `ecommerce_config` |

Todas con RLS `FORCE` + policy `tenant_isolation` (salvo las globales `cuentas_clientes_web`
y `tokens_cuenta_web`). Verificadas con roundtrip (downgrade/upgrade) y chain completo
desde `base`.

## Dependencias nuevas

`cloudinary`, `resend`, `slowapi`, `itsdangerous` (para `SessionMiddleware` de OAuth).
Ya estaban: `authlib`, `httpx`, `python-multipart`, `openpyxl`.

## Tests (85 verdes)

- **Unit:** `test_ecommerce_domain`, `test_cloudinary_adapter` (mock), `test_resend_adapter`
  (mock).
- **Integración:** `test_password_reset`, `test_registro_cliente_web`, `test_checkout_flow`,
  `test_rls_ecommerce` (cuenta global compra en 2 tenants sin cruce), `test_oauth_flow`
  (simula el callback de Google).
- Los servicios externos se prueban con **mocks** (sin llamadas reales), según el criterio
  de cierre.

## Verificación end-to-end

```bash
poetry run alembic upgrade head          # 0003→0004→0005
poetry run python -m scripts.seed        # tenant piloto (o --clean para resetear)
poetry run pytest                        # 85 verdes
```

Flujo storefront (Swagger): `register/public` → `verify-email` → `login` → agregar al
carrito (`X-Tenant-Slug`) → `checkout` → pedido `ecommerce` + URL WhatsApp.
Staff: `forgot-password` → (email) → `reset-password` → `login`.

## Pendiente / fuera de alcance (post-MVP)

POS completo · cliente_fiel automático por umbral (`puntos_config.reglas_fidelidad`) ·
dashboards/reportes · segmentación automática · secuencias/advisory-locks para códigos ·
lógica del agente IA y canje de puntos (tablas listas) · editor CMS (tablas listas) ·
verificación en vivo de Cloudinary/Resend/Google (requiere cargar credenciales reales).
