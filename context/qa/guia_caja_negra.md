# Guía de pruebas de caja negra — Backend WEBBY

Recomendación de **caminos de prueba manuales** (Swagger `/docs`, Postman o `curl`) para
validar el backend completo desde afuera, sin mirar el código. Pensada para ejecutarse
contra `webby_dev` ya sembrado (`python -m scripts.seed`). No reemplaza los 85 tests
automatizados; los complementa con los flujos que un humano debería recorrer.

**Tenant piloto:** `piel-radiante-bo` · **admin:** `admin@pielradiante.bo` / `Admin12345`.

Convención: ✅ = debe funcionar · ⛔ = debe ser rechazado con un error HTTP **limpio**
(nunca un 500 con traceback).

---

## 0. Preparación

1. Resetear datos: `python -m scripts.seed --clean` (deja el tenant piloto limpio).
2. Levantar: `uvicorn src.main:app --reload` → abrir `http://localhost:8000/docs`.
3. Tener a mano **dos tenants** para probar aislamiento: crear un segundo tenant por SQL/seed
   alternativo, o registrar datos en el piloto y comparar con un tenant vacío.
4. Guardar tokens: cada login devuelve `access_token` (15 min) y `refresh_token`.

---

## 1. Autenticación del staff

| Camino | Esperado |
|---|---|
| Login con credenciales correctas | ✅ 200 + access/refresh |
| Login con password incorrecta | ⛔ 401 |
| Login con `tenant_slug` inexistente | ⛔ 401/404 |
| Usar `access_token` en `GET /auth/me` | ✅ 200 (usuario_id, roles) |
| Usar un token vencido/manipulado | ⛔ 401 |
| `POST /auth/refresh` con refresh válido | ✅ 200 + nuevos tokens |
| `refresh` con un refresh ya rotado/revocado | ⛔ 401 |
| `POST /auth/logout` y luego usar el access viejo | access sigue 15 min (stateless); el refresh queda revocado |
| `cambiar-password` con la **misma** contraseña | ⛔ 422 |
| `forgot-password` (email existente) → ver enlace en consola → `reset-password` | ✅ 204, login con la nueva |
| `forgot-password` con email **inexistente** | ✅ 204 igual (no revela) |
| `reset-password` con token inválido/expirado/reusado | ⛔ 422 |

---

## 2. Roles y autorización (matriz)

Crear un usuario `vendedor` (`POST /usuarios` con `rol_nombre=vendedor`) y repetir acciones
con su token vs. el de `admin`:

| Acción | admin | vendedor | cliente_web |
|---|---|---|---|
| Crear/editar producto | ✅ | ✅ | ⛔ 401/403 |
| **Eliminar/desactivar** producto | ✅ | ⛔ 403 | ⛔ |
| Importar clientes Excel | ✅ | ⛔ 403 | ⛔ |
| **Cancelar** pedido | ✅ | ⛔ 403 | ⛔ |
| Confirmar venta | ✅ | ✅ | ⛔ |
| `GET /usuarios`, `PUT /usuarios/{id}/roles` | ✅ | ⛔ 403 | ⛔ |
| Endpoints `/ecommerce/me`, `/carrito/checkout` con token de **staff** | ⛔ 401 (token equivocado) |

Probar también: endpoint protegido **sin** header `Authorization` → ⛔ 401.

---

## 3. Multi-tenant / RLS (lo más crítico)

1. Crear un producto/cliente en el tenant piloto.
2. Crear un **segundo tenant** con su propio admin.
3. Con el token del segundo tenant, intentar `GET`/editar el recurso (por su `id`) del piloto
   → ⛔ 404 (no debe verlo ni tocarlo; el `id` "no existe" para él).
4. `GET` de listados con cada token → cada uno ve **solo lo suyo**.
5. Storefront: misma **cuenta global** comprando en dos tiendas (ver §10) → los pedidos de una
   tienda no aparecen en la otra.

---

## 4. Catálogo

- Crear producto: nombre vacío ⛔ 422; nombre válido ✅ (el **slug se genera solo**, no se
  envía).
- Crear dos productos con el mismo nombre → el segundo slug queda único (`...-2`).
- Categorías: crear una **madre** y una hija con `parent_id` válido ✅; `parent_id`
  inexistente ⛔ 404 (no 500).
- Marcas, etiquetas: alta + asociación a producto.
- Variantes: solo en productos `tipo=variable` (en `simple` ⛔ 422).
- **Imágenes (multipart):** `POST /productos/{id}/imagenes` subiendo un archivo →
  en dev sin Cloudinary devuelve una URL no-op ✅; exactamente una imagen `es_principal`.
- Búsqueda FTS: `GET /catalogo/productos?busqueda=...` con acentos y parciales.
- Soft delete: desactivar producto → no aparece en listados públicos, sí con filtro de admin.

---

## 5. Precios (público vs profesional)

1. Setear precio en la lista **Público** (default) y en **Profesional** para un producto.
2. Cliente `tipo=publico`: el pedido toma el precio público.
3. Cliente `tipo=profesional` **sin** lista asignada → toma público (¡es lo correcto!).
4. Asignar la lista profesional: `POST /crm/clientes/{id}/lista-precios` → ahora el pedido
   toma el precio **profesional**. (Activación **manual** por diseño.)
5. Precio con vigencia (`valido_hasta` pasado) → se ignora, cae a default.

---

## 6. Inventario

- Registrar entrada de stock; consultar stock; `stock_disponible = actual - reservado`.
- Ajuste que dejaría stock negativo ⛔ 409 (`StockInsuficienteError`).
- Crear pedido → reserva stock (disponible baja, actual no); confirmar → actual baja.
- Cancelar pedido → libera la reserva.
- `GET` movimientos: son **append-only** (entrada/reserva/salida/liberacion/ajuste), nunca se
  editan/borran.
- Productos con stock ≤ mínimo → aparecen en "stock bajo".

---

## 7. CRM

- Crear cliente → `codigo_cliente` autogenerado `CLI-00001`, `00002`, ...
- Direcciones/contactos: una sola `es_principal` a la vez.
- Cliente `empresa`: `razon_social` + contactos múltiples.
- Importar Excel (`POST /crm/clientes/importar`): archivo válido → reporte OK/fallidos;
  emails duplicados → actualiza en vez de duplicar; archivo corrupto ⛔ 422.

---

## 8. Pedidos (núcleo)

- Crear pedido con ítems → estado `nuevo`, snapshots de nombre/precio inmutables.
- Pedido sin ítems ⛔ 422; cantidad ≤ 0 ⛔ 422; producto inexistente ⛔ 404.
- **Confirmar venta** (Unit of Work): baja stock + movimiento `salida` + historial, todo
  atómico. Confirmar uno ya confirmado ⛔ 409.
- Cancelar (solo admin): libera reservas + historial.
- Transición de estado inválida ⛔ 409/422.
- Venta presencial: crea directo en `confirmado` y descuenta stock.
- `GET /pedidos/{id}/whatsapp` → URL `wa.me/{numero}?text=...` (requiere WhatsApp configurado).
- Reordenar: clona ítems en un pedido nuevo (revalida stock).

---

## 9. Auditoría / trazabilidad

- Tras crear/editar como admin, revisar (vía SQL o un futuro endpoint) que la fila tenga
  `creado_por` / `actualizado_por` = el `usuario_id` autenticado, y `creado_en`/`actualizado_en`.
- Escrituras del storefront (cliente web) → `creado_por` nulo, pero `origen='web'` en el
  `Cliente`.

---

## 10. E-commerce / storefront (Bloque nuevo)

Header obligatorio en operaciones por tienda: `X-Tenant-Slug: piel-radiante-bo`.

1. **Registro público** (`/ecommerce/auth/register/public`): ✅ 201, `verificado=false`.
   Email duplicado ⛔ 409. Password débil ⛔ 422. Revisar el email de verificación en consola.
2. **Verificar email** (`GET /ecommerce/auth/verify-email?token=...`) → `verificado=true`.
3. **Registro profesional**: declara `tipo_declarado=profesional` + `datos_profesionales`
   (el precio profesional NO se activa hasta que el admin asigne la lista al `Cliente`).
4. **Login** → access/refresh de `cliente_web`. Usar ese token en `/ecommerce/me`.
5. **Carrito anónimo:** sin token, con header `X-Cart-Session: <uuid>` → agregar ítems.
   Luego loguear y verificar **fusión** del carrito anónimo con el de la cuenta.
6. Agregar más unidades de las que hay en stock ⛔ 409.
7. **Checkout** (`POST /ecommerce/carrito/checkout`, autenticado): ✅ pedido `canal=ecommerce`,
   total correcto, carrito vacío, URL de WhatsApp; aparece en `/ecommerce/me/pedidos`.
   Carrito vacío ⛔ 422.
8. **RLS cuenta global:** la misma cuenta compra en `tienda1`; en `tienda2` (otro
   `X-Tenant-Slug`) su historial está vacío y el carrito no se cruza.
9. **OAuth Google:** sin credenciales → `/ecommerce/auth/google` ⛔ 503 (graceful). Con
   credenciales reales → redirect a Google → callback crea/loguea la cuenta (verificada).
10. **Reset password web**: `/ecommerce/auth/forgot-password` → email → `reset-password`.
11. `X-Tenant-Slug` inexistente ⛔ 404.

---

## 11. Servicios externos (fallback)

- **Sin** `CLOUDINARY_*`: subir imagen → URL no-op, no rompe.
- **Sin** `RESEND_API_KEY`: los emails se imprimen en consola (revisar el log).
- Cargar credenciales reales en `.env` y repetir → imagen real en Cloudinary, email real por
  Resend. (Verificación en vivo, pendiente de claves.)

---

## 12. Producción (con `ENVIRONMENT=production`)

- `GET /docs`, `/redoc`, `/openapi.json` → ⛔ 404 (ocultos).
- Más de 5 logins/min desde la misma IP → ⛔ 429 (rate limiting).
- Petición desde un `Origin` fuera de `ALLOWED_ORIGINS` → bloqueada por CORS.
- `DATABASE_URL` de Neon con `?ssl=require` conecta correctamente.

---

## 13. Transversal (en cualquier endpoint)

- JSON malformado / campos faltantes ⛔ 422 con `{"detail": {...}}` (forma unificada).
- IDs inexistentes ⛔ 404; violaciones de unicidad/FK ⛔ 409 (nunca 500).
- Idempotencia del seed: `python -m scripts.seed` dos veces no duplica datos.

> Recomendación de orden para una pasada completa: §1 → §2 → §3 → §4 → §5 → §6 → §7 → §8 →
> §10 (storefront) → §9/§11/§12/§13. Anotar cualquier 500 o mensaje confuso para corregirlo.
