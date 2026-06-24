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

from src.config.database import engine
from src.config.settings import settings
from src.modules.catalogo.infrastructure.router import router as catalogo_router
from src.modules.crm.infrastructure.router import router as crm_router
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
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="Backend núcleo de WEBBY (Parte 1: tenants + usuarios + auth).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(usuarios_router)
    app.include_router(tenants_router)
    app.include_router(catalogo_router)
    app.include_router(precios_router)
    app.include_router(inventario_router)
    app.include_router(crm_router)
    app.include_router(pedidos_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "app": settings.app_name,
            "environment": settings.environment,
        }

    return app


app = create_app()
