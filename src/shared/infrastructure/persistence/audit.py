"""Auditoría automática de `creado_por` / `actualizado_por` (capa infrastructure).

Diseño (para no ensuciar la firma de cada use case):
- `current_actor` es un ContextVar por request. La dependency `get_current_principal`
  lo setea con el `usuario_id` autenticado.
- `UoW.set_tenant` vuelca ese valor a `session.info['actor_id']` al abrir la
  transacción.
- El listener `before_flush` de abajo lee `session.info['actor_id']` y estampa las
  columnas `creado_por` (en inserts) y `actualizado_por` (en updates) de cualquier
  modelo que tenga esos atributos (los que usan `AuditMixin`).

En escrituras públicas / de cliente web no hay staff autenticado → el actor queda
en `None` y las columnas se dejan nulas (el campo `origen='web'` registra el canal).
"""

from __future__ import annotations

from contextvars import ContextVar
from uuid import UUID

from sqlalchemy import event
from sqlalchemy.orm import Session

# Actor (usuario autenticado) del request en curso. Task-local: cada request corre
# en su propia task asyncio con su copia del contexto, así que no se filtra entre
# requests concurrentes.
current_actor: ContextVar[UUID | None] = ContextVar("current_actor", default=None)


@event.listens_for(Session, "before_flush")
def _stamp_audit_fields(session: Session, flush_context, instances) -> None:
    actor = session.info.get("actor_id")
    if actor is None:
        return
    for obj in session.new:
        if hasattr(type(obj), "creado_por") and getattr(obj, "creado_por", None) is None:
            obj.creado_por = actor
    for obj in session.dirty:
        if not hasattr(type(obj), "actualizado_por"):
            continue
        if session.is_modified(obj, include_collections=False):
            obj.actualizado_por = actor
