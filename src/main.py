"""Punto de entrada FastAPI (capa infrastructure).

App factory: registra middlewares, routers de cada módulo y los exception handlers
que traducen errores de dominio a HTTP.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.sessions import SessionMiddleware

from src.config.database import engine
from src.config.settings import settings
from src.shared.infrastructure.api.rate_limit import limiter
from src.modules.catalogo.infrastructure.router import router as catalogo_router
from src.modules.crm.infrastructure.router import router as crm_router
from src.modules.ecommerce.infrastructure.router import router as ecommerce_router
from src.modules.inventario.infrastructure.router import router as inventario_router
from src.modules.pedidos.infrastructure.router import router as pedidos_router
from src.modules.precios.infrastructure.router import router as precios_router
from src.modules.tenants.infrastructure.router import router as tenants_router
from src.modules.usuarios.infrastructure.router import router as usuarios_router
from src.shared.infrastructure.api.errors import register_exception_handlers

logging.basicConfig(level=logging.INFO if not settings.debug else logging.DEBUG)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    # En producción se ocultan /docs y /redoc (y el schema OpenAPI público).
    docs_kwargs: dict = (
        {"docs_url": None, "redoc_url": None, "openapi_url": None}
        if settings.is_production
        else {}
    )
    app = FastAPI(
        title=settings.app_name,
        version="0.3.0",
        description="Backend de WEBBY — SaaS multi-tenant (Partes 1-3).",
        lifespan=lifespan,
        **docs_kwargs,
    )

    # Rate limiting (slowapi): activo solo en producción (ver rate_limit.py).
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,  # lista blanca (ALLOWED_ORIGINS en prod)
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Sesión firmada (cookie) — la usa authlib para el estado del flujo OAuth2.
    app.add_middleware(SessionMiddleware, secret_key=settings.jwt_secret_key)

    register_exception_handlers(app)

    app.include_router(usuarios_router)
    app.include_router(tenants_router)
    app.include_router(catalogo_router)
    app.include_router(precios_router)
    app.include_router(inventario_router)
    app.include_router(crm_router)
    app.include_router(pedidos_router)
    app.include_router(ecommerce_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.environment,
        }

    return app


app = create_app()
