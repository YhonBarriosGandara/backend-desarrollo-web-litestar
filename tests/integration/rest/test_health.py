"""Pruebas de integración para los endpoints de estado y las rutas de documentación OpenAPI."""

from collections.abc import Iterator

import pytest
from litestar.testing import TestClient

from fincas_backend.infrastructure.config.settings import AppSettings
from fincas_backend.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Proveer un TestClient de Litestar respaldado por configuración determinista de pruebas."""
    settings = AppSettings(
        _env_file=None,
        app_name="Fincas & Users API",
        app_env="test",
        jwt_secret="integration-test-secret-key-at-least-32-chars",
    )
    app = create_app(settings=settings)
    with TestClient(app=app) as test_client:
        yield test_client


@pytest.mark.parametrize("endpoint", ["/api/v1/health", "/health"])
def test_health_endpoints_return_expected_payload(client: TestClient, endpoint: str) -> None:
    """Los endpoints de estado versionado y raíz devuelven cargas útiles equivalentes."""
    response = client.get(endpoint)

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "Fincas & Users API",
        "environment": "test",
    }


def test_openapi_schema_exposes_bearer_auth_security_scheme(client: TestClient) -> None:
    """El esquema OpenAPI se sirve en /docs/openapi.json con el esquema BearerAuth."""
    response = client.get("/docs/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    bearer_auth = schema["components"]["securitySchemes"]["BearerAuth"]
    assert bearer_auth["type"] == "http"
    assert bearer_auth["scheme"] == "bearer"
    assert bearer_auth["bearerFormat"] == "JWT"


def test_swagger_docs_returns_html(client: TestClient) -> None:
    """El endpoint de documentación Swagger UI devuelve HTTP 200 con contenido HTML."""
    response = client.get("/docs/swagger")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "swagger" in response.text.lower()
