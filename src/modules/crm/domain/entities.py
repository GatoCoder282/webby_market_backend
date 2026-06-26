"""Entidades del módulo CRM (capa domain, pura).

Parte 2 Bloque A: entidad Cliente (lo que precios/pedidos necesitan). Direcciones,
contactos y segmentos se agregan en el Bloque B.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.shared.domain.entity import Entity

TIPOS_CLIENTE = ("publico", "profesional", "empresa")


def formatear_codigo_cliente(numero: int) -> str:
    """Regla de dominio: CLI-{NNNNN} (5 dígitos con ceros)."""
    return f"CLI-{numero:05d}"


@dataclass(eq=False, kw_only=True)
class Cliente(Entity):
    tenant_id: UUID
    codigo_cliente: str
    nombre: str
    tipo: str = "publico"
    apellido: str | None = None
    razon_social: str | None = None
    email: str | None = None
    telefono: str | None = None
    whatsapp: str | None = None
    nit_ci: str | None = None
    profesion: str | None = None
    titulo: str | None = None
    activo: bool = True
    notas: str | None = None
    origen: str | None = None
    cuenta_cliente_id: UUID | None = None  # vínculo con la cuenta global (ecommerce)
    creado_en: datetime | None = None

    @property
    def nombre_completo(self) -> str:
        if self.tipo == "empresa" and self.razon_social:
            return self.razon_social
        return " ".join(p for p in (self.nombre, self.apellido) if p)

    @property
    def es_profesional(self) -> bool:
        return self.tipo == "profesional"


@dataclass(eq=False, kw_only=True)
class ClienteDireccion(Entity):
    tenant_id: UUID
    cliente_id: UUID
    direccion_completa: str
    nombre: str | None = None
    ciudad: str | None = None
    es_principal: bool = False


@dataclass(eq=False, kw_only=True)
class ClienteContacto(Entity):
    tenant_id: UUID
    cliente_id: UUID
    nombre: str
    cargo: str | None = None
    email: str | None = None
    telefono: str | None = None
    es_principal: bool = False


@dataclass(eq=False, kw_only=True)
class Segmento(Entity):
    tenant_id: UUID
    nombre: str
    descripcion: str | None = None
    reglas: dict | None = None
