"""Pruebas unitarias para validar los entregables de documentación y Postman."""

import json
from pathlib import Path
from typing import Any

import pytest

ROOT_DIR = Path(__file__).resolve().parents[3]
POSTMAN_COLLECTION_PATH = ROOT_DIR / "postman" / "fincas-litestar.postman_collection.json"
README_PATH = ROOT_DIR / "README.md"

POSTMAN_V21_SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
REQUIRED_COLLECTION_VARIABLES = {
    "base_url",
    "token",
    "user_id",
    "finca_id",
    "login_email",
    "login_password",
}
EMPTY_INITIAL_VARIABLES = {"token", "user_id", "finca_id", "login_email", "login_password"}
REQUIRED_FINCA_CREATE_FIELDS = {
    "id",
    "nombre",
    "num_hectareas",
    "propietario",
    "capataz",
    "pais",
    "departamento",
    "ciudad",
    "produce_leche",
    "produce_cereales",
    "produce_frutas",
    "produce_verduras",
}
FORBIDDEN_SECRET_PATTERNS = (
    "neon.tech",
    "$2a$",
    "$2b$",
    "Admin1234",
    "admin@example.com",
)


def _iter_postman_requests(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extraer recursivamente todos los elementos de solicitud de la colección Postman."""
    collected: list[dict[str, Any]] = []
    for item in items:
        if "request" in item:
            collected.append(item)
        if "item" in item:
            collected.extend(_iter_postman_requests(item["item"]))
    return collected


def _extract_request_path(request: dict[str, Any]) -> str:
    """Normalizar la ruta de solicitud Postman sin el prefijo {{base_url}}."""
    url = request["url"]
    if isinstance(url, dict):
        raw = str(url.get("raw", ""))
    else:
        raw = str(url)
    return raw.removeprefix("{{base_url}}")


def _extract_test_script(item: dict[str, Any]) -> str:
    """Concatenar las líneas del script de prueba (listen == 'test') de un ítem."""
    for event in item.get("event", []):
        if event.get("listen") == "test":
            exec_lines = event.get("script", {}).get("exec", [])
            return "\n".join(exec_lines)
    return ""


def test_postman_collection_schema_auth_and_variables() -> None:
    """La colección Postman debe cumplir el esquema v2.1.0, Bearer auth y variables seguras."""
    assert POSTMAN_COLLECTION_PATH.is_file()
    collection = json.loads(POSTMAN_COLLECTION_PATH.read_text(encoding="utf-8"))

    info = collection["info"]
    assert info["schema"] == POSTMAN_V21_SCHEMA
    assert isinstance(info["name"], str) and info["name"].strip()
    assert isinstance(info["description"], str) and info["description"].strip()

    auth = collection["auth"]
    assert auth["type"] == "bearer"
    assert {"key": "token", "value": "{{token}}", "type": "string"} in auth["bearer"]

    variables_by_key = {item["key"]: item for item in collection["variable"]}
    assert REQUIRED_COLLECTION_VARIABLES.issubset(variables_by_key.keys())
    assert (
        variables_by_key["base_url"]["value"]
        == "https://backend-desarrollo-web-litestar.onrender.com"
    )

    for key in EMPTY_INITIAL_VARIABLES:
        assert variables_by_key[key]["value"] == ""


def test_postman_collection_contains_required_endpoints_and_scripts() -> None:
    """La colección debe cubrir salud, OpenAPI, auth, usuarios, fincas y pruebas RBAC."""
    collection = json.loads(POSTMAN_COLLECTION_PATH.read_text(encoding="utf-8"))
    assert len(collection["item"]) == 5

    requests = _iter_postman_requests(collection["item"])
    method_paths = {
        (item["request"]["method"].upper(), _extract_request_path(item["request"]))
        for item in requests
    }

    expected_method_paths = {
        ("GET", "/health"),
        ("GET", "/api/v1/health"),
        ("GET", "/docs/openapi.json"),
        ("POST", "/api/v1/auth/register"),
        ("POST", "/api/v1/auth/login"),
        ("POST", "/api/v1/users"),
        ("GET", "/api/v1/users"),
        ("GET", "/api/v1/users/{{user_id}}"),
        ("PUT", "/api/v1/users/{{user_id}}"),
        ("DELETE", "/api/v1/users/{{user_id}}"),
        ("POST", "/api/v1/fincas"),
        ("GET", "/api/v1/fincas"),
        ("GET", "/api/v1/fincas/{{finca_id}}"),
        ("PUT", "/api/v1/fincas/{{finca_id}}"),
        ("DELETE", "/api/v1/fincas/{{finca_id}}"),
    }
    assert expected_method_paths.issubset(method_paths)

    public_paths = {
        "/health",
        "/api/v1/health",
        "/docs/openapi.json",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
    }
    for item in requests:
        path = _extract_request_path(item["request"])
        if path in public_paths:
            assert item["request"]["auth"] == {"type": "noauth"}

    login_item = next(
        item
        for item in requests
        if item["request"]["method"] == "POST"
        and _extract_request_path(item["request"]) == "/api/v1/auth/login"
    )
    login_body = json.loads(login_item["request"]["body"]["raw"])
    assert login_body == {"email": "{{login_email}}", "password": "{{login_password}}"}
    login_script = _extract_test_script(login_item)
    assert 'pm.collectionVariables.set("token"' in login_script
    assert "access_token" in login_script
    assert "200" in login_script

    create_user_item = next(
        item
        for item in requests
        if item["request"]["method"] == "POST"
        and _extract_request_path(item["request"]) == "/api/v1/users"
        and "403" not in item["name"]
    )
    assert 'pm.collectionVariables.set("user_id"' in _extract_test_script(create_user_item)

    create_finca_item = next(
        item
        for item in requests
        if item["request"]["method"] == "POST"
        and _extract_request_path(item["request"]) == "/api/v1/fincas"
    )
    finca_body = json.loads(create_finca_item["request"]["body"]["raw"])
    assert set(finca_body.keys()) == REQUIRED_FINCA_CREATE_FIELDS
    assert 'pm.collectionVariables.set("finca_id"' in _extract_test_script(create_finca_item)

    rbac_folder = next(folder for folder in collection["item"] if "RBAC" in folder.get("name", ""))
    rbac_items = _iter_postman_requests(rbac_folder["item"])
    assert len(rbac_items) >= 3
    assert any(
        item["request"].get("auth") == {"type": "noauth"}
        and _extract_request_path(item["request"]) == "/api/v1/fincas"
        for item in rbac_items
    )


def test_readme_documents_architecture_rbac_postman_and_cloud_deploy() -> None:
    """El archivo README.md debe documentar arquitectura, RBAC, Postman y despliegue."""
    assert README_PATH.is_file()
    readme_text = README_PATH.read_text(encoding="utf-8")
    assert readme_text.strip()

    expected_fragments = (
        "Litestar",
        "Arquitectura Hexagonal",
        "/api/v1/users",
        "/api/v1/fincas",
        "/docs/swagger",
        "/docs/openapi.json",
        "base_url",
        "login_email",
        "login_password",
        "fincas-seed-admin",
        "uv run pytest",
        "uv run ruff check src tests",
    )
    for fragment in expected_fragments:
        assert fragment in readme_text


@pytest.mark.parametrize(
    "artifact_path",
    [README_PATH, POSTMAN_COLLECTION_PATH],
    ids=["readme", "postman_collection"],
)
def test_deliverables_contain_no_leaked_secrets(artifact_path: Path) -> None:
    """Los entregables no deben filtrar secretos, hashes bcrypt ni hosts privados de Neon."""
    content = artifact_path.read_text(encoding="utf-8")
    lowered = content.lower()

    for forbidden in FORBIDDEN_SECRET_PATTERNS:
        assert forbidden not in content
        assert forbidden.lower() not in lowered
