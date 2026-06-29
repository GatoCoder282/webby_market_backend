# Plan de Implementación — Backend WEBBY (Parte 2 de 3)

> Plan aprobado para esta iteración. El documento de cierre se guardará en
> `context/iterations/iteracion_02.md` al finalizar.

## Contexto

La Parte 1 dejó funcionando auth multi-tenant + RLS + `tenants`/`usuarios` + stub de
`catalogo` (26 tests verdes). La **Parte 2** construye el backend de negocio: completar
`catalogo`, y agregar `precios`, `inventario`, `crm` y `pedidos`, más dos piezas de
soporte mínimas (`organizacion` y `ecommerce_config`).

Arquitectura **hexagonal por módulo** (igual que `usuarios/`): `domain` puro →
`application` sobre ports → `infrastructure` concreta. Se reutilizan `base_model.py`,
`repository.py` (`SQLAlchemyRepository._tenant_id`), el `UnitOfWork` y `deps.py`
(`require_admin`/`require_staff`/`get_uow`/`Principal`).

## Decisiones confirmadas
1. **Entrega con checkpoint**: Bloque A (camino crítico) → pausa → Bloque B (CRM completo).
2. **Módulo `organizacion` mínimo** + almacén default sembrado.
3. **Checkout web diferido a Parte 3**: pedidos los crea el `staff` (`require_staff`).
4. **Full-text search pragmático**: columna `tsvector` generada (`spanish`) + GIN.

> ⚠️ Consultar SIEMPRE la documentación oficial antes de cada pieza no trivial.

## Estrategia de migraciones
Una sola migración `0002` crea TODAS las tablas de la Parte 2 (FK `pedidos.cliente_id →
clientes.id` resuelven). Mismo patrón RLS que `0001` (`FORCE` + policy `tenant_isolation`).

## BLOQUE A — camino crítico
- A0: plan + openpyxl + port `StorageService` (+ adapter no-op).
- A1: `organizacion/` (Sucursal, Almacen) + `ObtenerAlmacenPrincipal`.
- A2: `catalogo/` completo (Categoria árbol, Marca, Producto+, Variante, Imagen, Relacion,
  Etiqueta) + FTS (tsvector generada + GIN). Soft delete, slug único, simple/variable.
- A3: `precios/` con **Strategy** (`PrecioPublicoStrategy`/`PrecioProfesionalStrategy`),
  `ListaDePrecios` (una default), `Precio`, `ObtenerPrecioParaCliente`.
- A4: `inventario/` (Inventario, MovimientoInventario append-only, `StockInsuficienteError`).
  Stock nunca negativo; cada cambio genera movimiento en la misma transacción (UoW).
- A5: `pedidos/` (máquina de estados, Factory `CrearPedido`, **UoW `ConfirmarVenta`**,
  `CancelarPedido`, **Builder WhatsApp**, venta presencial) + soporte mínimo de `Cliente`
  (código `CLI-NNNNN`, `AsignarListaDePrecios`).
- A6: migración `0002` (todas las tablas + RLS + GIN) + extender seed (sucursal/almacén,
  listas Público[default]/Profesional, categorías Corporal/Facial/Aparatología, whatsapp).
- A7: tests (unit + integración, incl. `test_confirmar_venta_uow`) + verificación → CHECKPOINT.

## BLOQUE B — CRM completo
- `crm/`: direcciones, contactos, segmentos, `ListarClientes` con filtros,
  `ImportarClientesDesdeExcel` (openpyxl), endpoints `/crm/...`.
- Tests CRM + documento de cierre `context/iterations/iteracion_02.md`.

## Patrones
Repository · Unit of Work (ConfirmarVenta/CancelarPedido) · Strategy (precios) ·
Factory (CrearPedido) · Builder (WhatsApp).
