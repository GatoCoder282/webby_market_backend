# PIEL RADIANTE BO — Documento de Requerimientos & Historias de Usuario
### v0.3 — BORRADOR
 
**PIEL RADIANTE BO**
 
Plataforma E-Commerce + CRM
 
*Tenant piloto de la plataforma SaaS Webby*
 
*Documento de Requerimientos Funcionales, No Funcionales e Historias de Usuario*
 
| **Versión** | v0.3 — Borrador |
| --- | --- |
| **Fecha** | Junio 2025 |
| **Autor** | Equipo de Desarrollo |
| **Estado** | **EN DEFINICIÓN — Documento vivo** |
| **Alcance** | Bolivia — Distribuidora de cosmetología profesional |
 
---
 
# 1. Descripción General del Proyecto
 
PIEL RADIANTE BO es el tenant piloto de Webby (plataforma SaaS multi-tenant), operando inicialmente con dos módulos principales integrados:
 
| **E-Commerce (Front-end público)** | **CRM Interno (Back-office)** |
| --- | --- |
| Catálogo de productos de cosmetología profesional dirigido a fisioestéticas, médicos estéticos y profesionales del área de la piel en Bolivia. Permite navegar el catálogo, registrarse como cliente o profesional, armar un pedido y redirigir la compra a WhatsApp para coordinar entrega y pago. Con pronta implementación de generación o integración de QR fijo para realizar el pago, hasta que se integre una API bancaria para manejar QRs automáticamente. | Panel administrativo interno para gestionar inventario, clientes, ventas (online y presenciales), pedidos recibidos por WhatsApp, análisis de datos y reportes. Accesible solo para el staff interno (2 personas inicialmente) con roles definidos y escalable a más colaboradores. El objetivo es que esto puedan tenerlo más empresas — Piel Radiante BO es el tenant piloto. |
 
## 1.1 Contexto de Negocio
 
- Empresa distribuidora de productos de cosmetología de origen extranjero en Bolivia.
- Mercado principal: fisioestéticas en Santa Cruz; expansión a todo Bolivia.
- Canal actual: visitas presenciales y WhatsApp. Esta plataforma es el paso hacia la digitalización.
- Sin NIT/licencia formal todavía — los pagos y envíos se coordinan manualmente vía WhatsApp.
- Catálogo: 100–1.000 productos en 3 categorías: Corporal, Facial, Aparatología.
## 1.2 Módulos del Sistema
 
- Módulo 1: E-Commerce público (catálogo, carrito, registro, pedido → WhatsApp)
- Módulo 2: CRM/Back-office (inventario, ventas, clientes, pedidos, reportes)
---
 
# 2. Stack Tecnológico
 
Stack definido para el proyecto. Las decisiones priorizan calidad arquitectónica y preparación para escalar sobre velocidad de entrega.
 
## 2.1 Backend
 
| **Capa / Categoría** | **Tecnología elegida** | **Justificación** |
| --- | --- | --- |
| **Framework** | **FastAPI (Python)** | Alto rendimiento async, documentación automática con OpenAPI/Swagger, tipado nativo con Pydantic. |
| **ORM** | **SQLAlchemy** | Estándar de la industria en Python. Compatibilidad total con arquitectura hexagonal modular (Repository Pattern). |
| **Migraciones DB** | **Alembic** | Integración nativa con SQLAlchemy. Control de versiones del esquema de base de datos. |
| **Autenticación** | **JWT + OAuth2 (authlib)** | JWT para sesiones stateless. OAuth2 para login con Google (solo clientes web). Hashing con bcrypt. |
| **Validación** | **Pydantic v2** | Incluido en FastAPI. Define schemas de request/response con validación automática. |
| **Storage imágenes** | **Cloudinary (adapter aislado)** | Tier gratuito 25GB. Preparado para migración a VPS/S3 cambiando solo el adapter de storage. |
| **Email transaccional** | **Resend** | API simple. Tier gratuito para recuperación de contraseña y confirmación de registro. |
| **Variables de entorno** | **python-dotenv** | Gestión de configuración por ambiente (dev/prod). |
 
## 2.2 Frontend
 
| **Capa / Categoría** | **Tecnología elegida** | **Justificación** |
| --- | --- | --- |
| **Framework** | **Next.js 14+ (React)** | SSR/SSG para SEO del catálogo. Routing integrado. El catálogo necesita ser indexado por Google. |
| **Estado global** | **Zustand** | Liviano y sin boilerplate. Ideal para carrito, sesión de usuario y estado del CRM. |
| **Peticiones / caché** | **TanStack Query (React Query)** | Loading states, caché automático, revalidación. Estándar moderno para datos del servidor. |
| **Formularios** | **React Hook Form + Zod** | Par perfecto: React Hook Form para rendimiento, Zod para validación de schemas tipados. |
| **UI / Estilos** | **Tailwind CSS + shadcn/ui** | Componentes sin dependencia pesada. Permite diseño custom natural/orgánico sin luchar contra el framework. |
| **Routing** | **Next.js App Router** | Integrado en Next.js. No requiere librería adicional. |
| **WhatsApp redirect** | **wa.me (query params)** | No requiere librería. Se construye la URL con el resumen del pedido como parámetro. |
| **Monorepo tooling** | **Turborepo + pnpm workspaces** | Gestión eficiente de múltiples apps y packages compartidos. Caché de builds incremental. Permite compartir UI, tipos y utils sin duplicar configuración entre apps. |
 
## 2.3 Infraestructura y Despliegue
 
| **Capa / Categoría** | **Tecnología elegida** | **Justificación** |
| --- | --- | --- |
| **Hosting Backend** | **Render** | Experiencia previa del equipo. Soporta FastAPI con Gunicorn/Uvicorn. Tier gratuito para inicio. |
| **Hosting Frontend** | **Vercel** | Match natural con Next.js. Deploy automático desde GitHub. Wildcard domains (`*.webby.com`) para multi-tenant sin deploys adicionales por tenant. |
| **Base de datos** | **Neon Tech (PostgreSQL serverless)** | Branching dev/prod, backups automáticos, tier gratuito generoso. RLS nativo. Conexión directa con SQLAlchemy. |
| **Almacenamiento** | **Cloudinary** | Imágenes de productos. Preparado para migración si se adquiere VPS o espacio propio. |
| **Control versiones** | **GitHub (2 repos)** | `webby-backend` y `webby-frontend` como repos separados. `webby-frontend` usa monorepo interno con Turborepo. |
| **Contenedores** | **Sin Docker en MVP** | Equipo pequeño, entorno local con uvicorn directo. Docker se incorpora si se migra a VPS. |
 
## 2.4 Decisiones de Stack Resueltas y Pendientes
 
| **Tema** | **Estado** |
| --- | --- |
| **Activación perfil profesional** | **Resuelta: activación MANUAL.** El admin asigna la lista de precios profesional tras revisar credenciales. No automática en MVP. |
| **Arquitectura de repositorios frontend** | **Resuelta: Monorepo** (Turborepo + pnpm workspaces). Ver sección 3.2. |
| **Acceso al e-commerce por tenant** | **Resuelta: subdominio por tenant** (`pielradiante.webby.com`). Wildcard domain en Vercel, resolución por middleware Next.js. |
| **Estructura del panel admin** | **Resuelta: panel unificado Webby** (`app.webby.com`). Módulos habilitados por feature flags según plan. |
| **Pasarela de pago sin NIT** | Fuera de MVP. Alternativas a evaluar: PayPal (no requiere NIT boliviano), Stripe Atlas, Tigo Money. PENDIENTE. |
| **Branding Piel Radiante BO** | Logo, paleta, tipografía y concepto visual. Estilo: natural/orgánico. **PENDIENTE — se define antes de iniciar el storefront.** |
| **Dominio final** | Dominio bajo el nombre Piel Radiante. Sin adquirir. Operación temporal con `pielradiante.webby.com`. |
 
---
 
# 3. Arquitectura del Sistema
 
## 3.1 Arquitectura de Despliegue — Visión General
 
Se adopta una arquitectura de **Monolito Desacoplado (Decoupled Monolith)**: frontend y backend como aplicaciones independientes que se comunican vía API REST, sin fragmentación en microservicios.
 
**Justificación:**
- Equipo pequeño (3 devs + 1 apoyo) — los microservicios agregan complejidad operativa sin beneficio real en esta etapa.
- La arquitectura interna hexagonal modular ya provee la modularidad necesaria para escalar el código sin escalar infraestructura.
- Si en el futuro hay necesidad (crecimiento de usuarios, equipo), se pueden extraer módulos del monolito sin rediseñar desde cero.
| **Capa** | **Tecnología** | **Hosting** | **URL** |
| --- | --- | --- | --- |
| **Frontend E-Commerce** | Next.js + Tailwind + shadcn | Vercel | `pielradiante.webby.com` |
| **Frontend Dashboard** | Next.js + Tailwind + shadcn | Vercel | `app.webby.com` |
| **Backend API (FastAPI)** | FastAPI + SQLAlchemy | Render | API REST |
| **Base de Datos** | PostgreSQL serverless | Neon Tech | — |
| **Storage imágenes** | Cloudinary (adapter aislado) | Cloudinary CDN | — |
| **Email transaccional** | Resend | Resend Cloud | — |
 
## 3.2 Arquitectura de Despliegue — Frontend (Monorepo)
 
El frontend adopta una estructura de **monorepo con Turborepo y pnpm workspaces**, alojado en el repositorio `webby-frontend`. Esta decisión permite compartir componentes, tipos y utilidades entre todas las apps del ecosistema Webby sin duplicar configuración.
 
### 3.2.1 Estructura del monorepo
 
```
webby-frontend/
├── apps/
│   ├── ecommerce/     → storefront-beauty · pielradiante.webby.com
│   └── dashboard/     → Panel Webby · app.webby.com
└── packages/
    ├── ui/            → componentes shadcn/ui + Tailwind compartido
    ├── types/         → tipos TypeScript del dominio (Producto, Pedido, Cliente...)
    └── lib/           → API client, hooks base (useAuth, useTenant), utils
```
 
### 3.2.2 Apps del monorepo
 
| **App** | **Descripción** |
| --- | --- |
| **apps/ecommerce** (storefront-beauty) | Tienda pública del tenant. Next.js 14 con SSR/SSG para SEO. Resuelve el tenant activo desde el subdominio via middleware. En MVP implementa el vertical de cosmetología/belleza (`storefront-beauty`). A futuro se agregarán otros verticales. |
| **apps/dashboard** | Panel unificado Webby (`app.webby.com`). Acceso único para los operadores del tenant. Incluye módulos **Market** (CRM + inventario + pedidos), **Seller** (Agente IA — futuro), **CMS** (futuro) y **POS** (futuro). Los módulos visibles se controlan por feature flags según el plan contratado. |
 
### 3.2.3 Resolución de tenant en el e-commerce
 
El middleware de Next.js lee el header `host` de cada request e identifica el tenant activo:
 
```
pielradiante.webby.com → middleware lee host → resuelve tenant_id → branding + API con tenant_id
```
 
Vercel está configurado con **wildcard domain (`*.webby.com`)**, lo que permite agregar nuevos tenants sin crear nuevos deploys. El CMS futuro permitirá que cada tenant personalice su branding desde el dashboard.
 
### 3.2.4 Modelo de verticales
 
El e-commerce es un producto **white-label parametrizable por vertical de negocio**. MVP arranca con `storefront-beauty` únicamente — los demás verticales se construyen cuando exista un cliente confirmado.
 
| **Vertical** | **App** | **Estado** |
| --- | --- | --- |
| Cosmetología / Belleza | `storefront-beauty` | **MVP — Piel Radiante BO** |
| Vehículos / Concesionarias | `storefront-vehicles` | Futuro — pendiente cliente confirmado |
| Genérico / Base | `storefront-base` | Futuro — punto de partida para personalizaciones custom |
 
### 3.2.5 Modelo de tiers de personalización
 
| **Tier** | **Descripción** |
| --- | --- |
| **Webby Estándar** | Dashboard completo + template estándar del vertical correspondiente. El tenant opera con el branding del template sin modificaciones. |
| **Webby Premium** | Dashboard completo + template completamente customizado: branding propio, flujo de compra adaptado, componentes específicos del negocio. Precio diferencial. |
 
## 3.3 Arquitectura Interna del Backend — Hexagonal (Ports & Adapters)
 
El backend adopta **Arquitectura Hexagonal y modular** (también llamada Ports & Adapters), que garantiza que la lógica de negocio sea independiente de frameworks, bases de datos y servicios externos, y define claramente dónde vive el desarrollo de cada módulo.
 
### Capas del sistema
 
| **Capa** | **Responsabilidad** | **Ejemplos en el proyecto** |
| --- | --- | --- |
| **Domain** | Entidades, Value Objects y reglas de negocio puras. No depende de nada externo. | Producto, Pedido, Cliente, PrecioStrategy (público/profesional). |
| **Application** | Casos de uso / Services. Orquesta el dominio llamando a los ports. Aquí vive la lógica de negocio coordinada. | CrearPedidoUseCase, RegistrarClienteUseCase, AjustarStockService. |
| **Infrastructure** | Adapters concretos: FastAPI routers, repos SQLAlchemy, cliente Cloudinary, cliente Resend. | ProductoRepositorySQL, CloudinaryStorageAdapter, ResendEmailAdapter, FastAPI router `/productos`. |
 
### Principios aplicados
 
- **SOLID** — Single Responsibility en cada use case, Dependency Inversion entre capas (los use cases dependen de interfaces/ports, no de implementaciones).
- **Repository Pattern** — El domain define el port (interfaz `ProductoRepository`), Infrastructure provee el adapter (SQLAlchemy). Cambiar de DB = cambiar solo el adapter.
- **Strategy Pattern** — Lógica de precios encapsulada: `PrecioPublicoStrategy` y `PrecioProfesionalStrategy`. El carrito aplica la estrategia según el perfil del usuario.
- **Factory Pattern** — Creación de entidades complejas como Pedido (que requiere validar stock, calcular total, determinar tipo de precio).
- **Builder Pattern** — Construcción del mensaje de WhatsApp con el resumen del carrito (productos, cantidades, total en Bs., datos del cliente).
- **Unit of Work** — Patrón obligatorio para todas las operaciones que modifican estado.
## 3.4 Arquitectura del Frontend — MVVM
 
El frontend adopta el patrón **MVVM (Model-View-ViewModel)**, que es el fit natural de React con hooks. MVC fue descartado porque React no tiene un Controller claro — MVVM es idiomático al ecosistema.
 
| **Capa** | **Implementación** | **Ejemplos en el proyecto** |
| --- | --- | --- |
| **Model** | Datos del servidor gestionados con TanStack Query. | `useQuery` para productos, pedidos, clientes. Caché y revalidación automática. |
| **ViewModel** | Custom hooks con lógica de UI y transformaciones. | `useCart()`, `useAuth()`, `useTenant()`, `useProducts()`, `useOrderSummary()`. Aquí vive la lógica, no en los componentes. |
| **View** | Componentes React. Solo renderizan, no tienen lógica de negocio. | `ProductCard`, `CartDrawer`, `CheckoutSummary`, `ProfessionalRegisterForm`. |
 
## 3.5 Estructura de Repositorios
 
| **Repositorio** | **Estructura de carpetas (referencial)** |
| --- | --- |
| **webby-backend** | `src/` — raíz del proyecto<br>`  domain/` — entidades, value objects, ports<br>`  application/` — use cases, services<br>`  infrastructure/` — adapters, routers, repos SQL<br>`  config/` — settings, env vars<br>`alembic/` — migraciones de DB |
| **webby-frontend** (monorepo) | `apps/`<br>`  ecommerce/` — storefront-beauty (Next.js App Router)<br>`  dashboard/` — panel Webby (Next.js App Router)<br>`packages/`<br>`  ui/` — componentes shadcn/ui + Tailwind<br>`  types/` — tipos TS del dominio<br>`  lib/` — api client, hooks, utils |
 
---
 
# 4. Requerimientos Funcionales
 
*Prioridades: Alta = indispensable para MVP  |  Media = importante, segunda iteración  |  Baja = futuro*
 
## 4.1 E-Commerce — Catálogo y Navegación
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-01** | **Catálogo de productos** | Mostrar productos con imagen, nombre, descripción, precio según tipo de usuario (profesional / público). Tres categorías: Corporal, Facial, Aparatología. | **Alta** | *Pendiente* |
| **RF-02** | **Filtro y búsqueda** | Buscador por nombre, categoría, tipo de piel (ej: piel grasa) y otros atributos relevantes. | **Alta** | *Pendiente* |
| **RF-03** | **Detalle de producto** | Página individual con galería de imágenes, descripción completa, ingredientes/especificaciones, stock disponible y productos relacionados (recomendaciones de combinación). | **Alta** | *Pendiente* |
| **RF-04** | **Recomendaciones** | Sección 'Combina con' mostrando productos que se complementan entre sí. | **Media** | *Pendiente* |
| **RF-05** | **Precio por perfil** | El catálogo muestra precios diferenciados: precio profesional (con descuento) y precio público. El precio correcto se aplica automáticamente al autenticarse. | **Alta** | *Pendiente* |
 
## 4.2 E-Commerce — Usuarios y Registro
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-06** | **Registro público** | Formulario de registro básico: nombre, email, contraseña, teléfono. | **Alta** | *Pendiente* |
| **RF-07** | **Registro profesional** | Formulario extendido: nombre, email, contraseña, teléfono, profesión, título, número de carnet de identidad, nombre de empresa/estética (opcional). El perfil profesional habilita precios con descuento. **La activación es manual: el admin asigna la lista de precios profesional tras revisar las credenciales.** | **Alta** | *Pendiente* |
| **RF-08** | **Login con Google** | Autenticación OAuth2 con Google para agilizar el registro. Implementado con authlib. | **Media** | *Pendiente* |
| **RF-09** | **Registro obligatorio al comprar** | El sistema obliga al registro/login solo al momento de clicar 'Realizar Pedido'. Antes de eso, el usuario puede navegar libremente. | **Alta** | *Pendiente* |
| **RF-10** | **Historial de pedidos** | El usuario autenticado puede ver sus pedidos anteriores y re-ordenar con un clic. | **Media** | *Pendiente* |
| **RF-11** | **Recuperación de contraseña** | Flujo obligatorio de reseteo de contraseña por email vía Resend. | **Alta** | *Pendiente* |
| **RF-12** | **Programa de puntos / lealtad** | Sistema de puntos acumulables por compras confirmadas, canjeable en futuros pedidos. | **Baja** | *Futuro* |
 
## 4.3 E-Commerce — Carrito y Pedido
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-13** | **Carrito de compras** | Agregar, eliminar y modificar cantidades. El carrito persiste durante la sesión (Zustand store). | **Alta** | *Pendiente* |
| **RF-14** | **Resumen de pedido** | Vista resumen con productos, cantidades, precios unitarios y total antes de confirmar. | **Alta** | *Pendiente* |
| **RF-15** | **Redirección a WhatsApp** | Al confirmar pedido, el sistema genera un mensaje predefinido con el resumen completo (productos, cantidades, total en Bs.) y redirige al WhatsApp del vendedor vía wa.me. | **Alta** | *Pendiente* |
| **RF-16** | **WhatsApp de consulta** | Botón/ícono independiente en el sitio para abrir WhatsApp en modo consulta (no pedido). | **Alta** | *Pendiente* |
| **RF-17** | **Stock en tiempo real** | El carrito muestra disponibilidad y bloquea cantidades superiores al stock actual. | **Alta** | *Pendiente* |
 
## 4.4 CRM — Gestión de Inventario
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-18** | **CRUD de productos** | Crear, editar, eliminar y activar/desactivar productos desde el CRM. Campos: nombre, categoría, descripción, ingredientes, precio público, precio profesional, stock, imágenes (Cloudinary). | **Alta** | *Pendiente* |
| **RF-19** | **Ajuste de stock manual** | El admin puede incrementar o decrementar stock manualmente desde el CRM. | **Alta** | *Pendiente* |
| **RF-20** | **Descuento automático de stock** | Al confirmar una venta (física o digital), el sistema descuenta automáticamente las unidades vendidas del inventario. | **Alta** | *Pendiente* |
| **RF-21** | **Alertas de stock bajo** | Notificación interna cuando un producto cae por debajo de un umbral configurable. | **Media** | *Pendiente* |
 
## 4.5 CRM — Gestión de Pedidos
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-22** | **Bandeja de pedidos WhatsApp** | Los pedidos recibidos por WhatsApp se registran en una pestaña 'Pedidos Entrantes' del CRM. | **Alta** | *Pendiente* |
| **RF-23** | **Confirmar / cerrar venta** | El staff puede marcar un pedido como confirmado, lo que activa el descuento de stock y el registro de ingreso en ventas. | **Alta** | *Pendiente* |
| **RF-24** | **Registro de ventas físicas** | El staff puede registrar manualmente ventas presenciales con los mismos campos que una venta online. | **Alta** | *Pendiente* |
| **RF-25** | **Código de cliente** | Cada cliente tiene un código único generado automáticamente. Se puede buscar y filtrar por este código. | **Media** | *Pendiente* |
| **RF-26** | **Estados de pedido** | Los pedidos tienen estados: Nuevo, En coordinación, Confirmado, Cancelado. | **Alta** | *Pendiente* |
 
## 4.6 CRM — Gestión de Clientes
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-27** | **Base de datos de clientes** | Vista con todos los clientes registrados (online y cargados manualmente). Campos: código, nombre, tipo (profesional/público), empresa, teléfono, historial de compras. | **Alta** | *Pendiente* |
| **RF-28** | **Importación desde Excel** | El staff puede importar clientes existentes desde un archivo Excel durante la migración inicial. | **Alta** | *Pendiente* |
| **RF-29** | **Alta de usuarios CRM** | El admin puede crear cuentas de acceso al CRM para colaboradores con contraseña temporal y obligación de cambio al primer login. | **Alta** | *Pendiente* |
| **RF-30** | **Roles y permisos CRM** | Roles mínimos: Administrador (acceso total) y Vendedor (ventas y clientes; sin configuración). | **Media** | *Pendiente* |
 
## 4.7 CRM — Reportes y Análisis
 
| **ID** | **Nombre** | **Descripción** | **Prioridad** | **Estado** |
| --- | --- | --- | --- | --- |
| **RF-31** | **Dashboard de ventas** | Resumen visual: ventas del día/mes/año, productos más vendidos, clientes frecuentes. | **Media** | *Futuro* |
| **RF-32** | **Exportación a Excel/PDF** | Reportes descargables de inventario, ventas y clientes. | **Media** | *Futuro* |
| **RF-33** | **Análisis de datos avanzado** | Integración con herramientas de análisis (Google Analytics) para toma de decisiones. | **Baja** | *Futuro* |
 
---
 
# 5. Requerimientos No Funcionales
 
| **ID** | **Categoría** | **Descripción** | **Métrica / Meta** |
| --- | --- | --- | --- |
| **RNF-01** | **Rendimiento** | El e-commerce debe cargar la página principal y el catálogo en tiempos aceptables para conexiones móviles bolivianas. | *< 3 segundos en 4G* |
| **RNF-02** | **Disponibilidad** | La plataforma debe estar operativa durante el horario comercial boliviano con mínimas interrupciones. | *> 99% uptime mensual* |
| **RNF-03** | **Responsividad** | El e-commerce debe ser completamente usable en dispositivos móviles (320px+). El CRM puede priorizarse en desktop. | *Mobile-first e-commerce* |
| **RNF-04** | **Seguridad — Auth** | JWT stateless, bcrypt para hashing de contraseñas, OAuth2 con Google vía authlib, HTTPS obligatorio en todos los endpoints. | *OWASP Top 10 básico* |
| **RNF-05** | **Seguridad — Datos** | Los datos sensibles de clientes (CI, profesión) deben almacenarse cifrados en Neon/PostgreSQL. | *Cifrado en reposo* |
| **RNF-06** | **Seguridad — Roles** | RBAC en el CRM implementado en FastAPI con dependency injection. Vendedor no accede a configuración ni eliminación. | *RBAC implementado* |
| **RNF-07** | **Escalabilidad** | Arquitectura hexagonal con adapters aislados. Soporta hasta 5.000 productos y 500 clientes sin rediseño. | *Diseño modular* |
| **RNF-08** | **Mantenibilidad** | Código documentado, separación de capas (domain/application/infrastructure), Git + GitHub como control de versiones. | *Cobertura mínima docs* |
| **RNF-09** | **Usabilidad** | El flujo de compra (desde catálogo hasta WhatsApp) completable en máximo 5 pasos sin ayuda externa. | *≤ 5 pasos hasta pedido* |
| **RNF-10** | **Compatibilidad** | El e-commerce debe funcionar en Chrome, Safari y Firefox actuales (desktop y móvil). | *Últimas 2 versiones* |
| **RNF-11** | **Backup** | Backups automáticos diarios incluidos en Neon Tech (PostgreSQL serverless). | *Backup diario* |
| **RNF-12** | **Hosting** | Render (backend) + Vercel (frontend) + Neon (DB). Costo inicial dentro del tier gratuito; proyectado < $30/mes al escalar. | *< $30/mes estimado* |
| **RNF-13** | **SEO básico** | Next.js SSR/SSG para el catálogo. URLs amigables, meta-tags configurables, estructura semántica correcta. | *Core Web Vitals aceptables* |
| **RNF-14** | **Internacionalización** | Precios exclusivamente en bolivianos (Bs.). Idioma del sistema: español. | *Solo Bolivia / Bs.* |
| **RNF-15** | **Portabilidad — Storage** | El adapter de Cloudinary está aislado detrás de un port. Migración a VPS o S3 propio implica cambiar solo el adapter sin afectar la lógica de negocio. | *Adapter pattern* |
| **RNF-16** | **Multi-tenancy Frontend** | El e-commerce resuelve el tenant activo desde el subdominio (`*.webby.com`) via middleware Next.js. Agregar un nuevo tenant no requiere un nuevo deploy — solo configurar el subdominio en Vercel. | *Wildcard domain Vercel* |
| **RNF-17** | **Compartibilidad de código** | Los packages del monorepo (`ui`, `types`, `lib`) son consumidos por ambas apps (ecommerce y dashboard) sin duplicar configuración ni código. Cambiar el design system impacta todas las apps en el mismo commit. | *Monorepo Turborepo* |
 
---
 
# 6. Historias de Usuario
 
*Las historias están agrupadas por módulo. Estado inicial: todas en BACKLOG. Se actualizarán a medida que avance el desarrollo.*
 
## 6.1 Exploración del Catálogo
 
| **HU-01** | **Explorar el catálogo sin registrarse** |
| --- | --- |
| **Como...** | visitante anónimo del sitio |
| **Quiero...** | poder navegar el catálogo completo, ver imágenes, precios (precio público) y descripciones de productos sin necesidad de crear una cuenta |
| **Para...** | conocer la oferta de productos antes de comprometerme con un registro |
| **Criterios de Aceptación** | El catálogo es accesible sin autenticación. Se muestran precios al público. El usuario puede filtrar por categoría (Corporal, Facial, Aparatología). El buscador funciona por nombre y atributos. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-02** | **Buscar productos por tipo de necesidad** |
| --- | --- |
| **Como...** | profesional de la estética |
| **Quiero...** | buscar productos escribiendo términos como 'piel grasa' o 'hidratación profunda' y obtener resultados relevantes |
| **Para...** | encontrar rápidamente los productos adecuados para mis clientes sin revisar todo el catálogo |
| **Criterios de Aceptación** | El buscador retorna resultados relevantes para términos de uso/tipo de piel. Los resultados muestran imagen, nombre y precio. Se puede filtrar los resultados por categoría. Si no hay resultados, se muestra mensaje claro. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-03** | **Ver detalle y combinaciones de un producto** |
| --- | --- |
| **Como...** | cliente interesado en comprar |
| **Quiero...** | ver la página de detalle de un producto con descripción completa, ingredientes, imágenes y productos que se combinan bien con él |
| **Para...** | tener toda la información necesaria para tomar una decisión de compra informada |
| **Criterios de Aceptación** | La página muestra galería de imágenes, descripción, ingredientes/especificaciones. Se muestra el stock disponible. Existe una sección 'Combina con' con mínimo 1-3 productos relacionados. Hay un botón de agregar al carrito visible. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
## 6.2 Registro y Autenticación
 
| **HU-04** | **Registrarse como cliente público** |
| --- | --- |
| **Como...** | persona interesada en productos de belleza |
| **Quiero...** | crear una cuenta pública con mis datos básicos (nombre, email, contraseña, teléfono) en menos de 2 minutos |
| **Para...** | poder realizar pedidos y tener historial de mis compras |
| **Criterios de Aceptación** | El formulario solicita nombre, email, contraseña y teléfono. Se valida el email con enlace de confirmación vía Resend. Tras registro exitoso, el usuario accede automáticamente. Los precios mostrados corresponden al perfil público. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-05** | **Registrarse como profesional para acceder a precios especiales** |
| --- | --- |
| **Como...** | profesional de la cosmetología (esteticista, médico estético, dermatólogo) |
| **Quiero...** | registrarme con mis credenciales profesionales (título, CI, profesión) para acceder a precios con descuento |
| **Para...** | obtener los precios mayoristas que corresponden a mi actividad profesional |
| **Criterios de Aceptación** | El formulario profesional incluye: profesión, título, número de CI, empresa (opcional). El usuario puede registrarse vía Google OAuth2 y completar datos profesionales después. El sistema notifica al admin para que active manualmente los precios profesionales tras verificar las credenciales. Hasta la activación, el usuario ve precios públicos. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-06** | **Recuperar contraseña olvidada** |
| --- | --- |
| **Como...** | usuario registrado |
| **Quiero...** | solicitar un enlace de recuperación de contraseña a mi email |
| **Para...** | no perder acceso a mi cuenta si olvido mi contraseña |
| **Criterios de Aceptación** | Existe enlace '¿Olvidaste tu contraseña?' en la pantalla de login. Se envía email con enlace temporal (expira en 24h) vía Resend. El enlace permite establecer nueva contraseña. La contraseña anterior queda invalidada tras el cambio. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
## 6.3 Carrito y Pedido
 
| **HU-07** | **Armar carrito y enviar pedido por WhatsApp** |
| --- | --- |
| **Como...** | cliente registrado listo para comprar |
| **Quiero...** | agregar productos al carrito, revisar el resumen con precios y cantidades, y al confirmar ser redirigido a WhatsApp con el pedido ya redactado |
| **Para...** | coordinar fácilmente la entrega y el pago con el equipo de PIEL RADIANTE BO sin redactar el mensaje manualmente |
| **Criterios de Aceptación** | El carrito muestra nombre, imagen, precio y cantidad de cada producto. El total se calcula en tiempo real en bolivianos (Bs.). Al clicar 'Realizar Pedido', si no está autenticado, se muestra modal de registro/login. Tras autenticarse, se genera URL wa.me con el resumen del pedido y redirige al WhatsApp del vendedor. El mensaje incluye: lista de productos, cantidades, precios y total. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-08** | **Consultar por WhatsApp sin hacer pedido** |
| --- | --- |
| **Como...** | visitante con dudas sobre productos o entregas |
| **Quiero...** | acceder a un botón de WhatsApp de consulta disponible en cualquier página del sitio |
| **Para...** | resolver mis dudas directamente con el equipo sin necesidad de iniciar un proceso de compra |
| **Criterios de Aceptación** | Existe un botón flotante que abre WhatsApp con mensaje de consulta genérico. Este botón es independiente del carrito y del flujo de pedido. El botón es visible en móvil y desktop. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-09** | **Ver historial de pedidos y re-ordenar** |
| --- | --- |
| **Como...** | cliente recurrente |
| **Quiero...** | ver el historial de mis pedidos anteriores y poder repetir un pedido con un solo clic |
| **Para...** | ahorrar tiempo en futuras compras sin tener que recordar qué productos pedí antes |
| **Criterios de Aceptación** | La sección 'Mis Pedidos' muestra fecha, productos y total de cada pedido. El botón 'Re-ordenar' carga los mismos productos al carrito actual. Si un producto ya no está disponible, se indica claramente. |
| **Prioridad** | **Media** |
| **Estado** | *Backlog* |
 
## 6.4 CRM — Gestión de Inventario
 
| **HU-10** | **Agregar o editar un producto desde el CRM** |
| --- | --- |
| **Como...** | administrador del sistema |
| **Quiero...** | crear nuevos productos y editar los existentes (nombre, descripción, precios, stock, imágenes) desde el panel administrativo |
| **Para...** | mantener el catálogo actualizado sin necesidad de conocimientos técnicos |
| **Criterios de Aceptación** | El formulario de producto incluye todos los campos requeridos. Se pueden subir múltiples imágenes vía Cloudinary. Los cambios se reflejan en el e-commerce en tiempo real. Se puede activar/desactivar un producto sin eliminarlo. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-11** | **Ajustar stock manualmente** |
| --- | --- |
| **Como...** | administrador o vendedor |
| **Quiero...** | incrementar o decrementar el stock de cualquier producto desde el CRM |
| **Para...** | mantener el inventario sincronizado con la realidad física |
| **Criterios de Aceptación** | Existe una acción de ajuste de stock con campo de cantidad y motivo. El historial de ajustes queda registrado con fecha y usuario. El stock actualizado se refleja inmediatamente en el e-commerce. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
## 6.5 CRM — Gestión de Pedidos y Ventas
 
| **HU-12** | **Registrar un pedido recibido por WhatsApp** |
| --- | --- |
| **Como...** | vendedor del equipo interno |
| **Quiero...** | ingresar manualmente al CRM los pedidos que llegaron por WhatsApp |
| **Para...** | tener todos los pedidos centralizados en el sistema independientemente de cómo llegaron |
| **Criterios de Aceptación** | Existe formulario para registrar pedido: cliente, productos, cantidades, fecha, notas. Se puede asociar el pedido a un cliente existente o crear uno nuevo. El pedido queda en estado 'En coordinación' hasta ser confirmado. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-13** | **Confirmar una venta y actualizar inventario** |
| --- | --- |
| **Como...** | vendedor del equipo interno |
| **Quiero...** | marcar un pedido como 'Confirmado / Pagado' para que el sistema descuente el stock y registre el ingreso |
| **Para...** | mantener el inventario y las métricas de ventas actualizadas automáticamente |
| **Criterios de Aceptación** | El botón 'Confirmar Venta' está disponible en pedidos con estado 'En coordinación'. Al confirmar, el stock se descuenta automáticamente. La venta queda registrada con monto, fecha y vendedor. No se puede deshacer sin permisos de administrador. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-14** | **Registrar una venta presencial** |
| --- | --- |
| **Como...** | vendedor del equipo interno |
| **Quiero...** | registrar una venta que ocurrió de forma presencial (visita a estética) desde el CRM |
| **Para...** | incluir las ventas físicas en el historial y métricas del negocio |
| **Criterios de Aceptación** | Existe un formulario de 'Nueva Venta Presencial'. Se puede asociar a cliente existente o ingresar datos básicos del nuevo cliente. Al guardar, se descuenta el stock y se registra el ingreso. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
## 6.6 CRM — Administración de Usuarios
 
| **HU-15** | **Crear cuenta para un colaborador del CRM** |
| --- | --- |
| **Como...** | administrador del sistema |
| **Quiero...** | crear cuentas de acceso al CRM para nuevos miembros del equipo con rol y contraseña temporal |
| **Para...** | delegar tareas operativas sin compartir mis credenciales de administrador |
| **Criterios de Aceptación** | El admin puede crear usuarios con nombre, email, rol y contraseña temporal. En el primer login, el sistema obliga al usuario a cambiar su contraseña. Los roles disponibles son: Administrador y Vendedor. El admin puede desactivar cuentas sin eliminarlas. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
| **HU-16** | **Importar clientes desde Excel** |
| --- | --- |
| **Como...** | administrador durante la migración inicial |
| **Quiero...** | cargar el archivo Excel con los clientes existentes al CRM |
| **Para...** | no tener que ingresar manualmente cientos de clientes al iniciar operaciones |
| **Criterios de Aceptación** | El sistema acepta un archivo Excel con columnas definidas. Se validan los datos antes de importar (duplicados, campos faltantes). Se muestra un reporte de registros importados correctamente y los que fallaron. Los clientes importados reciben un código de cliente automático. |
| **Prioridad** | **Alta** |
| **Estado** | *Backlog* |
 
---
 
# 7. Pendientes por Definir y Fuera de Alcance MVP
 
## 7.1 Pendientes de Definición
 
| **Tema** | **Descripción / Pregunta** |
| --- | --- |
| **Identidad de marca — Piel Radiante BO** | Logo, paleta de colores, tipografía y concepto visual. Estilo: natural/orgánico. Sin definir aún. **Se aborda antes de iniciar el desarrollo del storefront-beauty.** |
| **UI/UX — Homepage y Checkout** | Hero section, secciones destacadas, carrito lateral vs página completa, menú móvil. Se definirá una vez definido el branding. |
| **Dominio final** | Dominio bajo el nombre Piel Radiante. Sin adquirir aún. Operación temporal con `pielradiante.webby.com`. |
| **Validación credenciales profesionales** | La activación del perfil profesional es manual en el MVP (admin asigna la lista de precios). Pendiente investigar si hay APIs para validar títulos profesionales bolivianos en el futuro. |
 
## 7.2 Funcionalidades Fuera del MVP (próximas versiones)
 
- Integración de pasarela de pago formal (requiere NIT y licencia de funcionamiento). Alternativas a evaluar: PayPal, Stripe Atlas.
- Integración de sistema de envíos/couriers (DHL, mensajería local).
- Chat en vivo en la plataforma (actualmente redirige a WhatsApp).
- Blog de contenidos y marketing de contenido.
- Newsletter y email marketing automatizado.
- Google Analytics y Hotjar / heatmaps.
- Wishlist y comparador de productos.
- Sistema de reviews y ratings de clientes.
- Múltiples direcciones de envío por usuario.
- Docker / contenedorización (se incorpora si se migra a VPS).
- Verticales adicionales de e-commerce: `storefront-vehicles` (concesionarias), `storefront-base` (genérico custom).
- POS completo: apertura/cierre de caja, sesión por sucursal, comprobante imprimible.
- Dashboards y reportes avanzados: exportación Excel/PDF, análisis de datos.
- Lógica del Agente IA (Webby Seller): conversación vía WhatsApp, crear pedidos, consultar catálogo.
- Lógica de puntos y cliente fiel automático: acumulación, canje, expiración, evaluación por umbral.
- Módulos adicionales del dashboard: Webby Seller (agente IA), CMS (editor de páginas estáticas), POS (caja).
---
 
# 8. Control de Cambios del Documento
 
| **Versión** | **Fecha** | **Descripción** | **Autor** | **Estado** |
| --- | --- | --- | --- | --- |
| **v0.1** | Abril 2025 | Creación inicial. Requerimientos funcionales, no funcionales y 16 historias de usuario. Nombre: ESTETICA BO. | Equipo Dev | *Superado* |
| **v0.2** | Abril 2025 | Cambio de nombre a PIEL RADIANTE BO. Incorporación de stack tecnológico completo y sección de arquitectura (Hexagonal, MVVM, estructura de repos, despliegue). | Equipo Dev | *Superado* |
| **v0.3** | Junio 2025 | Arquitectura frontend definida: monorepo Turborepo (`webby-frontend`), subdominio por tenant (`*.webby.com`), panel unificado Webby (`app.webby.com`). Modelo de verticales y tiers de personalización (sección 3.2). Resolución de tenant por middleware Next.js. Actualización de decisiones pendientes: activación profesional ahora manual. Nuevos RNF-16 y RNF-17. Backlog post-MVP ampliado. | Equipo Dev | **Activo** |
| **v1.0** | *Por definir* | *Documento aprobado con branding, wireframes e identidad visual. Inicio formal de desarrollo frontend.* | *—* | *Pendiente* |
 
---
 
*Este documento es de carácter interno y confidencial. Su contenido puede modificarse a lo largo del ciclo de vida del proyecto.*
 
*PIEL RADIANTE BO — Tenant piloto de Webby | Plataforma E-Commerce + CRM | Bolivia 2025*
 
*Confidencial — Solo uso interno*