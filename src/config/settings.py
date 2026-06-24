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

    # ─── OAuth2 Google (Parte 3) ───
    google_client_id: str | None = None
    google_client_secret: str | None = None

    # ─── Servicios externos (Parte 3) ───
    cloudinary_url: str | None = None
    resend_api_key: str | None = None

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Cacheado: una sola instancia por proceso (evita releer .env)."""
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
