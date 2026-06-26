"""Entidades del agente IA / interoperabilidad WhatsApp (capa domain, pura).

Parte 3 / Bloque D: SOLO estructura (campos). El agente de WhatsApp se desarrolla
por separado y leerá/escribirá estas tablas vía la API en el futuro; el esquema ya
está listo (migración 0005). Sin lógica de conversación acá.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.shared.domain.entity import Entity


@dataclass(eq=False, kw_only=True)
class AgenteConfig(Entity):
    tenant_id: UUID
    numero_whatsapp: str | None = None
    activo: bool = False
    modelo_ia: str | None = None
    instrucciones_sistema: str | None = None
    puede_crear_pedidos: bool = True
    puede_modificar_catalogo: bool = False
    puede_consultar_stock: bool = True
    webhook_url: str | None = None


@dataclass(eq=False, kw_only=True)
class AgenteConversacion(Entity):
    tenant_id: UUID
    numero_cliente: str
    cliente_id: UUID | None = None
    canal: str = "whatsapp"  # whatsapp | web
    estado: str = "activa"  # activa | cerrada
    contexto: dict | None = None
    creado_en: datetime | None = None


@dataclass(eq=False, kw_only=True)
class AgenteMensaje(Entity):
    tenant_id: UUID
    conversacion_id: UUID
    rol: str  # usuario | agente | sistema
    contenido: str
    # En la DB la columna es `metadata_json` (evita el atributo reservado `metadata`
    # de SQLAlchemy si en el futuro se mapea a un modelo).
    metadata_json: dict | None = None
    creado_en: datetime | None = None
