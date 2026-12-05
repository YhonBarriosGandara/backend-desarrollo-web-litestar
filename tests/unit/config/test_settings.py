"""Pruebas unitarias para la validación y normalización de la configuración."""

import pytest
from pydantic import ValidationError

from fincas_backend.infrastructure.config.settings import AppSettings

VALID_SECRET = "test-secret-key-with-at-least-32-chars"


def test_missing_jwt_secret_raises_validation_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """La ausencia de JWT_SECRET debe fallar la validación de configuración."""
    monkeypatch.delenv("JWT_SECRET", raising=False)

    with pytest.raises(ValidationError):
        AppSettings(_env_file=None)


@pytest.mark.parametrize(
    "invalid_secret",
    [
        "",
        "short-secret",
        "a" * 31,
        " " * 40,
        f"   {'a' * 31}   ",
    ],
)
def test_short_jwt_secret_raises_validation_error(invalid_secret: str) -> None:
    """Los secretos JWT con menos de 32 caracteres no blancos deben rechazarse."""
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, jwt_secret=invalid_secret)


def test_valid_jwt_secret_is_stripped_and_accepted() -> None:
    """Un secreto JWT válido con espacios alrededor se recorta y se acepta."""
    settings = AppSettings(_env_file=None, jwt_secret=f"  {VALID_SECRET}  ")

    assert settings.jwt_secret == VALID_SECRET


@pytest.mark.parametrize(
    ("raw_url", "expected_url"),
    [
        (
            "postgres://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb?sslmode=require",
            "postgresql+asyncpg://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb?sslmode=require",
        ),
        (
            "postgresql://user:pass@localhost:5432/fincas_db?sslmode=require",
            "postgresql+asyncpg://user:pass@localhost:5432/fincas_db?sslmode=require",
        ),
        (
            "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db",
        ),
    ],
)
def test_database_url_normalization_preserves_components(raw_url: str, expected_url: str) -> None:
    """Los esquemas Postgres se normalizan a asyncpg conservando host, base y parámetros."""
    settings = AppSettings(_env_file=None, jwt_secret=VALID_SECRET, database_url=raw_url)

    assert settings.database_url == expected_url


@pytest.mark.parametrize("blank_url", ["", "   "])
def test_blank_database_url_raises_validation_error(blank_url: str) -> None:
    """Las URLs de base de datos en blanco deben rechazarse."""
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, jwt_secret=VALID_SECRET, database_url=blank_url)


@pytest.mark.parametrize("invalid_port", [0, -1, 65536])
def test_invalid_app_port_raises_validation_error(invalid_port: int) -> None:
    """Los puertos fuera del rango 1..65535 deben rechazarse."""
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, jwt_secret=VALID_SECRET, app_port=invalid_port)


def test_port_env_alias_populates_app_port(monkeypatch: pytest.MonkeyPatch) -> None:
    """La variable de entorno PORT debe poblar app_port cuando APP_PORT no está definida."""
    monkeypatch.delenv("APP_PORT", raising=False)
    monkeypatch.setenv("PORT", "10000")

    settings = AppSettings(_env_file=None, jwt_secret=VALID_SECRET)

    assert settings.app_port == 10000


def test_app_port_takes_precedence_over_port_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """La variable APP_PORT debe funcionar y tener prioridad sobre PORT."""
    monkeypatch.setenv("APP_PORT", "9001")
    monkeypatch.setenv("PORT", "10000")

    settings = AppSettings(_env_file=None, jwt_secret=VALID_SECRET)

    assert settings.app_port == 9001


@pytest.mark.parametrize("invalid_expiration", [0, -60])
def test_non_positive_jwt_expiration_raises_validation_error(invalid_expiration: int) -> None:
    """Las duraciones de expiración JWT no positivas deben rechazarse."""
    with pytest.raises(ValidationError):
        AppSettings(
            _env_file=None,
            jwt_secret=VALID_SECRET,
            jwt_expiration_seconds=invalid_expiration,
        )
