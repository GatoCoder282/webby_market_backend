"""Cliente OAuth2 (authlib) para login de clientes web con Google (capa infrastructure).

Server-side flow con OpenID Connect. Sólo se registra el proveedor si hay
credenciales configuradas; si no, los endpoints responden 503 (graceful fallback).

Docs: https://docs.authlib.org/en/latest/client/starlette.html
"""

from __future__ import annotations

from authlib.integrations.starlette_client import OAuth

from src.config.settings import settings

oauth = OAuth()

if settings.google_oauth_configurado:
    oauth.register(
        name="google",
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        client_kwargs={"scope": "openid email profile"},
    )
