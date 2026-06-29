# PROMPT — Desarrollo Backend WEBBY
 
## Contexto del Proyecto
 
Estoy construyendo **WEBBY**, una plataforma SaaS multi-tenant para PYMES bolivianas, empezando con un primer cliente real (Piel Radiante BO, distribuidora de cosmetología profesional en Bolivia). El sistema integrará progresivamente: **E-Commerce, CRM, POS, CMS y Kiosko**, con interoperabilidad futura con un agente de ventas por WhatsApp.
 
En esta etapa me enfoco en el **backend del núcleo del sistema**: autenticación multi-tenant, catálogo de productos, inventario, clientes (CRM) y pedidos/ventas.
 
Soy desarrollador solo, trabajo ~4h/día, priorizo calidad de arquitectura sobre velocidad de entrega.
 
---
 
## Stack Tecnológico (NO NEGOCIABLE — usar exactamente esto)
 
| Categoría | Tecnología |
|---|---|
| Framework | FastAPI (Python 3.12+) |
| ORM | SQLAlchemy 2.0 (estilo declarativo, soporte async) |
| Migraciones | Alembic |
| Validación | Pydantic v2 |
| Autenticación | JWT (access + refresh tokens) + OAuth2 con Google vía authlib |
| Hashing | bcrypt (via passlib) |
| Base de datos | PostgreSQL (Neon Tech, serverless) |
| Storage de imágenes | Cloudinary, detrás de un adapter aislado |
| Email transaccional | Resend |
| Variables de entorno | python-dotenv |
| Gestor de dependencias | Poetry o pip con requirements.txt (a tu criterio, justificá la elección) |
 
---
 
## Arquitectura — Hexagonal/Modular (Ports & Adapters)
 
El backend DEBE seguir arquitectura hexagonal estricta, con tres capas claramente separadas para entender la estructura hexagonal que debe ir en cada modulo, ejemplificando:
 
```
src/
  domain/           → Entidades puras, Value Objects, reglas de negocio. CERO dependencias externas (sin SQLAlchemy, sin FastAPI, sin Pydantic).
  application/       → Use Cases / Services. Orquestan el dominio. Dependen de PORTS (interfaces), nunca de implementaciones concretas.
  infrastructure/     → Adapters concretos: routers FastAPI, repositories SQLAlchemy, cliente Cloudinary, cliente Resend, OAuth.
  config/            → Settings, variables de entorno, configuración de DB.
alembic/             → Migraciones de base de datos.
tests/               → Tests unitarios (domain/application) y de integración (infrastructure).
```
 
### Principios obligatorios
 
- **SOLID**, en especial **Dependency Inversion**: los use cases dependen de interfaces abstractas (ABC o Protocol de Python) definidas en `domain/ports/`, nunca de SQLAlchemy directamente.
- **Repository Pattern**: cada entidad principal tiene su `XRepository` (interfaz en domain) y su `XRepositorySQLAlchemy` (implementación en infrastructure).
- **Unit of Work**: implementar como context manager que agrupa operaciones de DB en una sola transacción atómica. Es OBLIGATORIO para cualquier operación que toque múltiples tablas (ej: confirmar una venta = cambiar estado de pedido + descontar stock + registrar movimiento de inventario, todo o nada).
- **Strategy Pattern**: para lógica de precios (precio público vs. precio profesional vs. futuras listas de precios).
- **Factory Pattern**: para creación de entidades complejas (ej: `Pedido`, que requiere validar stock, calcular totales, aplicar estrategia de precio).
- **Builder Pattern**: para construcción de mensajes complejos (ej: mensaje de WhatsApp con resumen de pedido).
- **Facade**: usar solo donde simplifique genuinamente una interfaz compleja hacia el exterior (ej: un caso de uso "ConfirmarVentaFacade" que internamente coordina inventario + ventas + notificaciones). No forzarlo si no aporta valor real.
- Evitar Singleton clásico de Python; usar Dependency Injection nativo de FastAPI (`Depends()`) para recursos compartidos (engine de DB, cliente Cloudinary, etc.)
---
 
## Multi-tenancy — Row-Level Security (Opción A)
 
- **TODAS las tablas** tienen una columna `tenant_id` (UUID, FK a `tenants.id`).
- El aislamiento se implementa con **Row Level Security (RLS) de PostgreSQL** a nivel de motor de base de datos, como defensa adicional a los filtros de aplicación.
- El `tenant_id` del usuario autenticado se extrae del JWT y se inyecta automáticamente en cada request (vía middleware o dependency de FastAPI), de forma que los repositories lo apliquen sin que cada use case tenga que pasarlo manualmente en cada llamada.
- Ninguna query debe poder cruzar tenants. Esto se debe poder verificar con tests automatizados (ej: un usuario del tenant A nunca puede leer/escribir datos del tenant B, ni explotando IDs adivinados).
- Todos los índices únicos deben ser compuestos con `tenant_id` (ej: `(tenant_id, sku)` en vez de `sku` solo), porque distintos tenants pueden compartir el mismo valor en campos como SKU, slug, email de cliente, etc.
- Usar UUID como primary key en todas las tablas (no IDs autoincrementales), para evitar que un tenant pueda inferir o enumerar recursos de otro tenant.
---
 
## Modelo de Datos — Alcance de esta etapa
 
Adjunto el modelo de datos completo en DBML (42 tablas). **Para esta primera etapa de desarrollo backend, priorizar e implementar en este orden:**
 
1. **Núcleo tenant**: `tenants`, `tenant_modulos`
2. **Usuarios y acceso**: `usuarios`, `roles`, `usuario_roles`, `sesiones`
3. **Estructura organizacional**: `sucursales`, `almacenes`
4. **Catálogo**: `categorias`, `marcas`, `productos`, `producto_imagenes`, `producto_variantes`, `producto_relaciones`, `etiquetas`, `producto_etiquetas`
5. **Precios e inventario**: `listas_de_precios`, `precios`, `inventario`, `movimientos_inventario`
6. **CRM**: `clientes`, `cliente_listas_precios`, `cliente_direcciones`, `segmentos`, `cliente_segmentos`
7. **Pedidos y ventas**: `pedidos`, `pedido_items`, `pedido_estados_historial`
8. **E-Commerce (mínimo)**: `cuentas_clientes_web`, `carritos`
Las tablas de Programa de Puntos, Agente IA, y CMS avanzado quedan en el modelo de datos pero **fuera del alcance de esta etapa** — solo dejar las migraciones preparadas si es trivial, sin implementar lógica de negocio aún.
 
---
 
## Reglas de Negocio Clave
 
- **Perfiles de cliente**: público y profesional. El profesional accede a precios con descuento (Strategy Pattern). Activación automática al completar el formulario de registro (sin revisión manual en MVP).
- **Pedidos multi-canal**: un mismo flujo de `Pedido` debe soportar canal `ecommerce`, `presencial`, `whatsapp`, `pos`, `kiosko`, `agente` — diseñar pensando en que más canales se sumarán.
- **Confirmar venta**: operación crítica transaccional (Unit of Work) — al confirmar, se debe: cambiar estado del pedido a "confirmado", descontar stock de cada item, registrar el movimiento de inventario correspondiente, todo en una sola transacción. Si algo falla, rollback completo.
- **Auditoría de inventario**: la tabla `movimientos_inventario` es de solo inserción (append-only), nunca se edita ni se borra.
- **Snapshots en pedidos**: `pedido_items` debe guardar `nombre_snapshot` y `precio_snapshot` — si el producto cambia después, el historial del pedido no se altera.
- **Auth**: JWT con access token de corta duración (~15 min) y refresh token (~7 días) almacenado hasheado en la tabla `sesiones`. Login con email/password y OAuth2 Google.
- **RBAC**: roles mínimos por tenant: Administrador (acceso total) y Vendedor (ventas y clientes, sin configuración ni eliminación). Implementar como dependencies de FastAPI (`require_admin`, `require_staff`, etc.), no como lógica dispersa en cada endpoint.
---
 
## Lo que necesito que generes
 
Quiero que actúes como un **arquitecto de software senior especializado en Python/FastAPI y arquitectura hexagonal modular**, y que:
 
1. Propongas la **estructura de carpetas completa** del proyecto (`webby-backend`), siguiendo exactamente las capas hexagonales descritas arriba.
2. Definas el **orden de implementación** sugerido dentro de esta etapa (qué construir primero: dominio puro, luego ports, luego un módulo vertical completo de ejemplo, etc.) — quiero ir construyendo de forma incremental y testeable, pero maximo en tres partes.
3. Implementes el **primer módulo vertical completo** como referencia de patrón a seguir en los demás: sugiero empezar por `tenants` + `usuarios` + autenticación (login, JWT, registro), porque todo lo demás depende de esto. Agrega modulos basicos tambien para hacer las pruebas de caja negra
4. Para cada archivo que generes, indiques en qué capa vive y por qué.
5. Incluyas el **setup inicial del proyecto**, creando el entorno virtual y ademas: `pyproject.toml` o `requirements.txt`, estructura de configuración con Pydantic Settings, conexión a Neon vía SQLAlchemy async, primera migración de Alembic.
6. Incluyas tests unitarios básicos del dominio (sin DB) y al menos un test de integración del endpoint de login.
7. Documentes brevemente en comentarios o un README cómo correr el proyecto localmente.
8. Dejar todo listo para que en una segunda ejecucion terminar el desarrollo casi en su totalidad del backend, dejar lo mas complejo o con falta de decision para una tercera iteracion.
9. Deja listo el proyecto para conectarlo y subirlo a un repositorio en github al finalizar esta primera parte

**Antes de generar código, si hay algo del modelo de datos, las reglas de negocio o el stack que no esté claro o que veas un riesgo arquitectónico, preguntame primero.** Prefiero resolver dudas de diseño antes de escribir código que después haya que refactorizar.
 
---
 
