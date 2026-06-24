# WEBBY Backend

Backend del núcleo de **WEBBY**, plataforma SaaS multi-tenant para PYMES bolivianas.
Tenant piloto: **Piel Radiante BO** (distribuidora de cosmetología profesional).

> **Parte 1 de 3.** Esta entrega deja las bases hexagonales + el primer módulo vertical
> completo (**tenants + usuarios + autenticación**) como patrón de referencia, con
> multi-tenancy reforzado por **Row-Level Security (RLS)** de PostgreSQL.

## Stack

FastAPI · SQLAlchemy 2.0 (async) · Alembic · Pydantic v2 · JWT (PyJWT) · OAuth2 Google
(authlib, Parte 3) · bcrypt (passlib) · PostgreSQL (Neon en prod) · Cloudinary/Resend
(Parte 3) · **Poetry**.

> ⚠️ **Consultar SIEMPRE la documentación oficial** ante cualquier duda de API: las
> librerías del stack evolucionan rápido. Ver la sección final.

## Arquitectura (Hexagonal / Ports & Adapters, organizada por módulo)

```
src/
  config/        settings y conexión a la DB (async + inyección de tenant para RLS)
  shared/        base transversal: domain (Entity/VO/excepciones/ports),
                 application (ports: PasswordHasher/TokenService/EmailSender),
                 infrastructure (base_model, UnitOfWork, security, api/deps+errors)
  modules/
    tenants/     domain · application · infrastructure
    usuarios/    domain · application · infrastructure   (incluye /auth)
    catalogo/    stub mínimo (pruebas de caja negra)
alembic/         migraciones (env async + 0001 con políticas RLS)
scripts/seed.py  bootstrap: primer tenant + rol admin + usuario admin
tests/           unit (dominio, sin DB) + integration (login + cross-tenant RLS)
```

Reglas de capa: `domain` es puro (sin SQLAlchemy/FastAPI/Pydantic); `application`
depende solo de **ports** (interfaces); `infrastructure` contiene los adapters concretos.
La inyección de dependencias se hace con `Depends()` de FastAPI.

## Requisitos

- Python 3.12+
- Poetry ([instalación](https://python-poetry.org/docs/#installation))
- PostgreSQL local (para dev y tests de integración)

## Puesta en marcha (local)

### 1. Crear el rol y las bases de datos

> **Importante para RLS:** el rol de la app **no** debe ser superusuario. Las migraciones
> activan `FORCE ROW LEVEL SECURITY`, de modo que el aislamiento aplica incluso al dueño
> de las tablas — pero un superusuario siempre saltaría RLS.

```sql
-- como superusuario (psql -U postgres)
CREATE ROLE webby_app WITH LOGIN PASSWORD 'webby_app' NOSUPERUSER;
CREATE DATABASE webby_dev  OWNER webby_app;
CREATE DATABASE webby_test OWNER webby_app;
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env
# editar .env: DATABASE_URL y JWT_SECRET_KEY
```

### 3. Instalar dependencias

```bash
poetry install
```

### 4. Migrar y sembrar

```bash
poetry run alembic upgrade head
poetry run python -m scripts.seed         # crea tenant piloto + admin
```

El seed imprime las credenciales del admin (email/contraseña y el `slug` del tenant).

### 5. Levantar el servidor

```bash
poetry run uvicorn src.main:app --reload
```

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 6. Probar el login

`POST /auth/login` con `{ "tenant_slug": "piel-radiante-bo", "email": "...", "password": "..." }`
→ devuelve `access_token` y `refresh_token`. Usar el access token como
`Authorization: Bearer <token>` en endpoints protegidos (p.ej. `GET /auth/me`).

## Tests

```bash
poetry run pytest                 # todo
poetry run pytest tests/unit      # dominio puro (sin DB)
poetry run pytest tests/integration   # requiere webby_test migrada
```

Los tests de integración incluyen `test_rls_cross_tenant.py`, que verifica que un usuario
del tenant A **no** puede leer ni escribir datos del tenant B (ni adivinando IDs).

## Multi-tenancy (resumen)

- Toda tabla con datos de negocio tiene `tenant_id` (UUID) y PK UUID.
- Índices únicos **compuestos con `tenant_id`** (p.ej. `(tenant_id, email)`).
- Filtro de aplicación en cada repositorio **+** RLS de PostgreSQL como defensa adicional.
- El `tenant_id` se setea por request con `set_config('app.current_tenant', ..., true)`
  (transaccional: seguro con el pooling de Neon/pgbouncer).
- La tabla `tenants` (registro raíz) no lleva RLS para permitir resolver el tenant por
  `slug` durante el login.

## Roadmap (3 partes)

- **Parte 1 (esta):** núcleo tenant + usuarios + auth + RLS + catálogo stub + tests.
- **Parte 2:** catálogo completo, precios+inventario (movimientos append-only), CRM,
  pedidos/ventas con Unit of Work (Confirmar Venta), Strategy de precios, Builder WhatsApp.
- **Parte 3:** OAuth2 Google (clientes web), Cloudinary + Resend, carritos e-commerce,
  importación Excel, endurecimiento RLS/pooling, puntos/agente IA/CMS.

## Documentación oficial (consultar siempre)

FastAPI · [SQLAlchemy 2.0 async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) ·
[Alembic](https://alembic.sqlalchemy.org/) · [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) ·
[authlib](https://docs.authlib.org/) · [PyJWT](https://pyjwt.readthedocs.io/) · passlib/bcrypt ·
[asyncpg](https://magicstack.github.io/asyncpg/) ·
[PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) ·
[Neon](https://neon.tech/docs) · Cloudinary · Resend.
