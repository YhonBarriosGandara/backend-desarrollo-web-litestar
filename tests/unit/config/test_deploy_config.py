"""Pruebas unitarias para validar los artefactos y configuraciones de despliegue."""

from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[3]


def test_dockerfile_uses_non_root_user_and_app_factory() -> None:
    """El Dockerfile debe ser multietapa, usar usuario no root y arrancar con --factory."""
    dockerfile_path = ROOT_DIR / "Dockerfile"
    assert dockerfile_path.is_file()

    content = dockerfile_path.read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    assert "FROM python:3.12-slim AS builder" in lines
    assert "USER appuser" in lines
    assert "USER root" not in lines
    assert "EXPOSE 8000" in lines
    assert any(
        line.startswith("CMD ") and "fincas_backend.main:create_app" in line and "--factory" in line
        for line in lines
    )


def test_dockerignore_excludes_local_artifacts_and_preserves_env_example() -> None:
    """El archivo .dockerignore debe excluir entorno local, cachés, pruebas y postman."""
    dockerignore_path = ROOT_DIR / ".dockerignore"
    assert dockerignore_path.is_file()

    entries = {
        line.strip()
        for line in dockerignore_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    expected = {
        ".git",
        ".venv",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
        "*.py[cod]",
        ".env",
        ".env.*",
        "!.env.example",
        "tests",
        "postman",
    }
    assert expected.issubset(entries)


def test_render_yaml_defines_web_service_without_hardcoded_secrets() -> None:
    """El archivo render.yaml debe validar el servicio Docker sin secretos ni URLs fijas."""
    render_path = ROOT_DIR / "render.yaml"
    assert render_path.is_file()

    raw_text = render_path.read_text(encoding="utf-8")
    assert "neon.tech" not in raw_text

    data = yaml.safe_load(raw_text)
    services = data["services"]
    assert len(services) == 1

    service = services[0]
    assert service["type"] == "web"
    assert service["name"] == "fincas-litestar-api"
    assert service["runtime"] == "docker"
    assert service["plan"] == "free"
    assert service["branch"] == "main"
    assert service["healthCheckPath"] == "/health"

    env_by_key = {item["key"]: item for item in service["envVars"]}
    assert env_by_key["APP_ENV"]["value"] == "production"
    assert env_by_key["DATABASE_URL"] == {"key": "DATABASE_URL", "sync": False}
    assert env_by_key["JWT_SECRET"] == {"key": "JWT_SECRET", "generateValue": True}
    assert env_by_key["JWT_ALGORITHM"]["value"] == "HS256"
    assert str(env_by_key["JWT_EXPIRATION_SECONDS"]["value"]) == "900"
    assert env_by_key["CORS_ORIGINS"]["value"] == '["*"]'


def test_procfile_runs_uvicorn_with_factory() -> None:
    """El Procfile debe definir el proceso web con Uvicorn y --factory."""
    procfile_path = ROOT_DIR / "Procfile"
    assert procfile_path.is_file()

    content = procfile_path.read_text(encoding="utf-8").strip()
    assert content == (
        "web: uvicorn fincas_backend.main:create_app --factory --host 0.0.0.0 --port ${PORT:-8000}"
    )


def test_compose_yaml_defines_postgres_and_api_services() -> None:
    """El archivo compose.yaml debe incluir los servicios postgres y api correctamente."""
    compose_path = ROOT_DIR / "compose.yaml"
    assert compose_path.is_file()

    raw_text = compose_path.read_text(encoding="utf-8")
    assert "neon.tech" not in raw_text

    data = yaml.safe_load(raw_text)
    services = data["services"]
    assert {"postgres", "api"}.issubset(services.keys())

    api_service = services["api"]
    assert api_service["build"] == {"context": ".", "dockerfile": "Dockerfile"}
    assert api_service["depends_on"]["postgres"]["condition"] == "service_healthy"
    assert api_service["ports"] == ["${APP_PORT:-8000}:8000"]

    env = api_service["environment"]
    assert env["APP_ENV"] == "development"
    assert "@postgres:5432/" in env["DATABASE_URL"]
    assert env["JWT_SECRET"].startswith("${JWT_SECRET:-")
    assert env["JWT_ALGORITHM"] == "HS256"
    assert int(env["JWT_EXPIRATION_SECONDS"]) == 900
