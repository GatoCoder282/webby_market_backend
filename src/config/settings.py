"""Configuración de la aplicación (capa config).

Lee variables de entorno / .env con Pydantic Settings v2. Es el único punto donde
se cargan secretos; el resto del código depende de `settings`, nunca de os.environ.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ─── App ───
    app_name: str = "WEBBY Backend"
    environment: str = "development"  # development | production | test
    debug: bool = True

    # ─── Base de datos ───
    database_url: str  # requerido (postgresql+asyncpg://...)

    # ─── JWT ───
    jwt_secret_key: str  # requerido
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # ─── CORS ───
    cors_origins: str = "http://localhost:3000"
    # Lista blanca de orígenes en producción (si está vacía, usa cors_origins).
    allowed_origins: str | None = None

    # ─── Frontend (enlaces en emails) ───
    frontend_url: str = "http://localhost:3000"

    # ─── OAuth2 Google (clientes web) ───
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str | None = None

    # ─── Cloudinary (storage de imágenes) ───
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None

    # ─── Resend (email transaccional) ───
    resend_api_key: str | None = None
    resend_from_email: str = "WEBBY <onboarding@resend.dev>"

    @property
    def cors_origins_list(self) -> list[str]:
        fuente = self.allowed_origins if self.allowed_origins else self.cors_origins
        return [o.strip() for o in fuente.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cloudinary_configurado(self) -> bool:
        return bool(
            self.cloudinary_cloud_name
            and self.cloudinary_api_key
            and self.cloudinary_api_secret
        )

    @property
    def resend_configurado(self) -> bool:
        return bool(self.resend_api_key)

    @property
    def google_oauth_configurado(self) -> bool:
        return bool(
            self.google_client_id
            and self.google_client_secret
            and self.google_redirect_uri
        )


@lru_cache
def get_settings() -> Settings:
    """Cacheado: una sola instancia por proceso (evita releer .env)."""
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
