"""Configuración de la aplicación cargada desde variables de entorno y archivos .env."""

from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Configuración tipada en tiempo de ejecución para el backend de fincas y usuarios."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Fincas & Users API"
    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("APP_PORT", "PORT"),
    )
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_seconds: int = Field(default=900, gt=0)
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        """Eliminar espacios alrededor y exigir una longitud mínima del secreto."""
        stripped = value.strip()
        if len(stripped) < 32:
            raise ValueError("jwt_secret debe tener al menos 32 caracteres.")
        return stripped

    @field_validator("database_url")
    @classmethod
    def validate_and_normalize_database_url(cls, value: str) -> str:
        """Rechazar URLs vacías y normalizar esquemas PostgreSQL para asyncpg."""
        normalized = value.strip()
        if not normalized:
            raise ValueError("database_url no debe estar vacía.")

        lower_value = normalized.lower()
        for prefix in ("postgres://", "postgresql://"):
            if lower_value.startswith(prefix):
                return f"postgresql+asyncpg://{normalized[len(prefix) :]}"

        return normalized
