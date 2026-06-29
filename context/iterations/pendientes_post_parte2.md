# Backlog post Parte 2 (caja negra v2) — para requerimientos de la próxima iteración

## ✅ Corregido en esta ronda
- **Slug 100% automático**: se quitó `slug` de los request de producto/categoría/marca/etiqueta.
  El sistema lo genera desde el nombre y garantiza unicidad por tenant. El usuario ya no
  puede enviar slug.
- **`parent_id` inválido** al crear categoría → antes daba **500** con traceback; ahora se
  valida que la categoría madre exista → **404** limpio.
- **Red de seguridad de integridad**: cualquier violación de FK/único no anticipada
  devuelve **409** JSON limpio (no un 500 con traceback gigante en la terminal).
- **`GET /usuarios`** (solo admin): lista los usuarios del tenant con sus roles.
- **WhatsApp** del tenant piloto seteado a `59167405100` (seed + webby_dev).

## 🔭 Para la próxima iteración (agregar a requerimientos)

### 1. Auditoría / trazabilidad (ALTA — cross-cutting)
Agregar a **todas** las tablas: `created_at`, `created_by`, `updated_at`, `updated_by`,
`deactivated_at`, `deactivated_by`. Poblar `*_by` con el usuario autenticado en cada
operación. Implica: mixin de auditoría, migración sobre todas las tablas, y pasar el
`usuario_id` del principal a todos los use cases de escritura. (También resuelve el
`creado_en: null` que aparece hoy en las respuestas, porque el valor se setearía en el
use case y no dependería del refresh post-commit.)

### 2. Roles y autorización (ALTA)
- Definir formalmente la **matriz rol × endpoint** (quién puede qué). Hoy: `admin` (todo) y
  `vendedor` (staff: ventas/clientes/catálogo, sin config ni borrados). Confirmar/ajustar.
- Evaluar más roles a futuro (ej. `bodeguero`, `cajero`).
- Endpoint para **gestionar roles** y asignación de roles a usuarios (hoy el rol se fija
  al crear el usuario).

### 3. Activación automática de precio profesional (MEDIA)
Hoy un cliente `tipo=profesional` recibe precio profesional **solo si** se le asignó
explícitamente la lista (`POST /crm/clientes/{id}/lista-precios`). Si no, cae a la lista
default (público). La spec pide "activación automática". Diseño propuesto: marcar la lista
con el tipo de cliente al que aplica (o un mapeo `tipo_cliente → lista` por tenant), para
que `profesional` use la lista profesional sin asignación manual por cliente.

### 4. Revisión de Clean Code (MEDIA)
- Documentar/normalizar conceptos del modelo (ej. `parent_id` = subcategorías).
- Revisar mensajes de error y validaciones de borde en todos los endpoints.
- Unificar el patrón de respuestas y los `204` vs cuerpos con mensaje.

### 5. Limpieza de datos de prueba (BAJA)
En `webby_dev` quedaron productos de la Parte 1 con `nombre` vacío y slugs raros
(`caca`, `producto`). No es un bug del código actual (hoy el nombre es obligatorio y el
slug es automático); son registros viejos. Conviene limpiarlos o re-sembrar la base dev.
