"""Schemas Pydantic del módulo ecommerce (capa infrastructure)."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


# ─── Auth / cuenta ───
class RegistroPublicoRequest(BaseModel):
    email: str
    password: str
    nombre: str | None = None
    telefono: str | None = None


class RegistroProfesionalRequest(BaseModel):
    email: str
    password: str
    nombre: str | None = None
    telefono: str | None = None
    datos_profesionales: dict | None = Field(
        default=None,
        description="titulo, ci, profesión — el admin los revisa para activar el precio profesional",
    )


class LoginWebRequest(BaseModel):
    email: str
    password: str


class RefreshWebRequest(BaseModel):
    refresh_token: str


class ForgotPasswordWebRequest(BaseModel):
    email: str


class ResetPasswordWebRequest(BaseModel):
    token: str
    password_nuevo: str


class EditarPerfilRequest(BaseModel):
    nombre: str | None = None
    telefono: str | None = None


class CuentaWebResponse(BaseModel):
    id: UUID
    email: str
    verificado: bool
    nombre: str | None = None
    telefono: str | None = None
    tipo_declarado: str | None = None


class TokensResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


# ─── Carrito ───
class AgregarItemRequest(BaseModel):
    producto_id: UUID
    cantidad: int = Field(gt=0)
    variante_id: UUID | None = None


class ActualizarCantidadRequest(BaseModel):
    cantidad: int = Field(ge=0)


class CarritoItemResponse(BaseModel):
    producto_id: UUID
    variante_id: UUID | None = None
    cantidad: int
    nombre_snapshot: str | None = None
    precio_snapshot: Decimal | None = None


class CarritoResponse(BaseModel):
    id: UUID
    items: list[CarritoItemResponse] = []


# ─── Perfil / checkout ───
class PedidoResumenResponse(BaseModel):
    id: UUID
    numero_pedido: str
    estado: str
    total: Decimal
    moneda: str


class PerfilResponse(BaseModel):
    cuenta: CuentaWebResponse
    pedidos: list[PedidoResumenResponse] = []


class CheckoutResponse(BaseModel):
    pedido_id: UUID
    numero_pedido: str
    total: Decimal
    moneda: str
    whatsapp_url: str
