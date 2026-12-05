"""Pruebas de integración E2E para autenticación JWT, RBAC, CRUDL de usuarios/fincas y seed CLI."""

import asyncio
import secrets
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from litestar.testing import TestClient

from fincas_backend.infrastructure.config import seed_admin
from fincas_backend.infrastructure.config.seed_admin import seed_admin_user
from fincas_backend.infrastructure.config.settings import AppSettings
from fincas_backend.main import create_app


def _make_settings(database_url: str = "sqlite+aiosqlite:///:memory:") -> AppSettings:
    """Construir configuración aislada de pruebas con secreto JWT efímero."""
    return AppSettings(
        _env_file=None,
        app_name="Fincas & Users API",
        app_env="test",
        database_url=database_url,
        jwt_secret=secrets.token_urlsafe(32),
    )


def _new_password() -> str:
    """Generar una contraseña efímera válida para pruebas sin literales fijos."""
    return f"ClaveE2E-{secrets.token_hex(6)}!"


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_in_client_db(
    client: TestClient,
    settings: AppSettings,
    *,
    name: str,
    email: str,
    password: str,
) -> bool:
    """Ejecutar seed_admin_user dentro del portal asíncrono del TestClient."""
    with client.portal() as portal:
        return portal.call(
            lambda: seed_admin_user(
                settings,
                name=name,
                email=email,
                password=password,
                container=client.app.state.container,
            )
        )


def _assert_no_secret_fields(payload: Any) -> None:
    """Verificar que ninguna respuesta JSON exponga contraseñas ni hashes."""
    if isinstance(payload, list):
        for item in payload:
            _assert_no_secret_fields(item)
        return
    if isinstance(payload, dict):
        assert "password" not in payload
        assert "password_hash" not in payload
        for value in payload.values():
            _assert_no_secret_fields(value)


def _assert_error_response(response: Any, expected_status: int) -> dict[str, Any]:
    """Comprobar el código HTTP esperado y la estructura ApiErrorResponse."""
    assert response.status_code == expected_status
    body = response.json()
    assert body["status"] == expected_status
    assert isinstance(body["message"], str) and body["message"].strip()
    return body


def _login_user(client: TestClient, email: str, password: str) -> dict[str, Any]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "Bearer"
    assert body["expires_in"] > 0
    assert isinstance(body["access_token"], str) and body["access_token"]
    _assert_no_secret_fields(body)
    return body


@pytest.fixture
def e2e_context() -> Iterator[tuple[TestClient, AppSettings]]:
    """Proveer una app Litestar completa con SQLite en memoria y TestClient."""
    settings = _make_settings()
    app = create_app(settings=settings)
    with TestClient(app=app, raise_server_exceptions=False) as test_client:
        yield test_client, settings


def test_unauthenticated_and_invalid_token_requests_return_401(
    e2e_context: tuple[TestClient, AppSettings],
) -> None:
    """Los endpoints protegidos de usuarios y fincas exigen token JWT válido."""
    client, _ = e2e_context
    sample_id = str(uuid4())

    protected_calls = [
        ("GET", "/api/v1/users", None),
        ("POST", "/api/v1/users", {}),
        ("GET", f"/api/v1/users/{sample_id}", None),
        ("GET", "/api/v1/fincas", None),
        ("POST", "/api/v1/fincas", {}),
        ("GET", f"/api/v1/fincas/{sample_id}", None),
        ("PUT", f"/api/v1/fincas/{sample_id}", {}),
        ("DELETE", f"/api/v1/fincas/{sample_id}", None),
    ]
    for method, path, payload in protected_calls:
        res = client.request(method, path, json=payload)
        _assert_error_response(res, 401)

    for bad_header in ("Basic abc", "Bearer", "Bearer token-invalido"):
        res_users = client.get("/api/v1/users", headers={"Authorization": bad_header})
        res_fincas = client.get("/api/v1/fincas", headers={"Authorization": bad_header})
        _assert_error_response(res_users, 401)
        _assert_error_response(res_fincas, 401)


def test_public_register_and_login_flow(
    e2e_context: tuple[TestClient, AppSettings],
) -> None:
    """El registro público crea un usuario MEMBER activo y login emite un JWT."""
    client, _ = e2e_context
    email = f"camila.{uuid4().hex[:8]}@agrocolombia.example"
    password = _new_password()

    register_res = client.post(
        "/api/v1/auth/register",
        json={"name": "Camila Mendoza", "email": f"  {email.upper()}  ", "password": password},
    )
    assert register_res.status_code == 201
    registered = register_res.json()
    _assert_no_secret_fields(registered)
    assert registered["name"] == "Camila Mendoza"
    assert registered["email"] == email
    assert registered["role"] == "MEMBER"
    assert registered["status"] == "ACTIVE"

    duplicate_res = client.post(
        "/api/v1/auth/register",
        json={"name": "Otra Camila", "email": email, "password": _new_password()},
    )
    _assert_error_response(duplicate_res, 409)

    login_payload = _login_user(client, email, password)
    assert login_payload["user"]["id"] == registered["id"]
    assert login_payload["user"]["role"] == "MEMBER"

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": _new_password()},
    )
    _assert_error_response(bad_login, 401)


def test_admin_users_crud_preserves_password_and_handles_conflicts_and_missing(
    e2e_context: tuple[TestClient, AppSettings],
) -> None:
    """El rol ADMIN gestiona usuarios completos sin perder contraseñas ni exponer hashes."""
    client, settings = e2e_context
    admin_email = f"admin.{uuid4().hex[:8]}@fincas.example"
    admin_password = _new_password()
    assert (
        _seed_in_client_db(
            client,
            settings,
            name="Administrador Principal",
            email=admin_email,
            password=admin_password,
        )
        is True
    )
    admin_token = _login_user(client, admin_email, admin_password)["access_token"]

    reviewer_email = f"revisor.{uuid4().hex[:8]}@fincas.example"
    reviewer_password = _new_password()
    create_res = client.post(
        "/api/v1/users",
        headers=_auth_headers(admin_token),
        json={
            "name": "Carlos Restrepo",
            "email": reviewer_email,
            "password": reviewer_password,
            "role": "REVIEWER",
            "status": "ACTIVE",
        },
    )
    assert create_res.status_code == 201
    reviewer = create_res.json()
    _assert_no_secret_fields(reviewer)
    assert reviewer["role"] == "REVIEWER"
    assert reviewer["status"] == "ACTIVE"

    duplicate_res = client.post(
        "/api/v1/users",
        headers=_auth_headers(admin_token),
        json={
            "name": "Duplicado",
            "email": reviewer_email.upper(),
            "password": _new_password(),
            "role": "MEMBER",
            "status": "ACTIVE",
        },
    )
    _assert_error_response(duplicate_res, 409)

    list_res = client.get("/api/v1/users", headers=_auth_headers(admin_token))
    assert list_res.status_code == 200
    users_list = list_res.json()
    _assert_no_secret_fields(users_list)
    assert {u["email"] for u in users_list} == {admin_email, reviewer_email}

    get_res = client.get(
        f"/api/v1/users/{reviewer['id']}",
        headers=_auth_headers(admin_token),
    )
    assert get_res.status_code == 200
    _assert_no_secret_fields(get_res.json())
    assert get_res.json()["id"] == reviewer["id"]

    _assert_error_response(
        client.get(f"/api/v1/users/{uuid4()}", headers=_auth_headers(admin_token)),
        404,
    )

    update_res = client.put(
        f"/api/v1/users/{reviewer['id']}",
        headers=_auth_headers(admin_token),
        json={
            "name": "Carlos Restrepo Actualizado",
            "email": reviewer_email,
            "role": "REVIEWER",
            "status": "ACTIVE",
            "password": None,
        },
    )
    assert update_res.status_code == 200
    updated_user = update_res.json()
    _assert_no_secret_fields(updated_user)
    assert updated_user["name"] == "Carlos Restrepo Actualizado"

    # La actualización sin password debe conservar intacta la contraseña original.
    _login_user(client, reviewer_email, reviewer_password)

    delete_res = client.delete(
        f"/api/v1/users/{reviewer['id']}",
        headers=_auth_headers(admin_token),
    )
    assert delete_res.status_code == 204
    assert delete_res.content == b""

    _assert_error_response(
        client.get(f"/api/v1/users/{reviewer['id']}", headers=_auth_headers(admin_token)),
        404,
    )


def test_rbac_enforcement_across_admin_member_and_reviewer_roles(
    e2e_context: tuple[TestClient, AppSettings],
) -> None:
    """Verifica permisos exactos RBAC y reglas de fincas para ADMIN, MEMBER y REVIEWER."""
    client, settings = e2e_context

    admin_email = f"admin.{uuid4().hex[:8]}@fincas.example"
    admin_password = _new_password()
    assert (
        _seed_in_client_db(
            client,
            settings,
            name="Admin E2E",
            email=admin_email,
            password=admin_password,
        )
        is True
    )
    admin_token = _login_user(client, admin_email, admin_password)["access_token"]

    member_email = f"miembro.{uuid4().hex[:8]}@fincas.example"
    member_password = _new_password()
    member_reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Laura Gómez", "email": member_email, "password": member_password},
    )
    assert member_reg.status_code == 201
    member_id = member_reg.json()["id"]
    member_token = _login_user(client, member_email, member_password)["access_token"]

    reviewer_email = f"revisor.{uuid4().hex[:8]}@fincas.example"
    reviewer_password = _new_password()
    reviewer_res = client.post(
        "/api/v1/users",
        headers=_auth_headers(admin_token),
        json={
            "name": "Andrés Mora",
            "email": reviewer_email,
            "password": reviewer_password,
            "role": "REVIEWER",
            "status": "ACTIVE",
        },
    )
    assert reviewer_res.status_code == 201
    reviewer_token = _login_user(client, reviewer_email, reviewer_password)["access_token"]

    # --- Permisos de MEMBER ---
    finca_id = f"finca-{uuid4().hex[:8]}"
    create_finca_res = client.post(
        "/api/v1/fincas",
        headers=_auth_headers(member_token),
        json={
            "id": finca_id,
            "nombre": "Finca La Esperanza",
            "num_hectareas": "12.50",
            "propietario": "Mateo Valencia",
            "capataz": "Jorge Salazar",
            "departamento": "Antioquia",
            "ciudad": "Jardín",
            "produce_leche": True,
            "produce_cereales": False,
            "produce_frutas": True,
            "produce_verduras": False,
        },
    )
    assert create_finca_res.status_code == 201
    created_finca = create_finca_res.json()
    assert created_finca["id"] == finca_id
    assert created_finca["pais"] == "Colombia"
    assert Decimal(created_finca["num_hectareas"]) == Decimal("12.50")
    assert Decimal(created_finca["metros_cuadrados"]) == Decimal("12.50") * Decimal("10000")
    assert created_finca["produce_leche"] is True
    assert created_finca["produce_frutas"] is True

    assert client.get("/api/v1/fincas", headers=_auth_headers(member_token)).status_code == 200
    assert (
        client.get(f"/api/v1/fincas/{finca_id}", headers=_auth_headers(member_token)).status_code
        == 200
    )

    update_finca_payload = {
        "nombre": "Finca La Esperanza Norte",
        "num_hectareas": "15.00",
        "propietario": "Mateo Valencia",
        "capataz": "Jorge Salazar",
        "departamento": "Antioquia",
        "ciudad": "Jardín",
        "pais": "Colombia",
        "produce_leche": True,
        "produce_cereales": True,
        "produce_frutas": False,
        "produce_verduras": False,
    }
    update_finca_res = client.put(
        f"/api/v1/fincas/{finca_id}",
        headers=_auth_headers(member_token),
        json=update_finca_payload,
    )
    assert update_finca_res.status_code == 200
    assert Decimal(update_finca_res.json()["metros_cuadrados"]) == Decimal("150000.00")

    _assert_error_response(
        client.delete(f"/api/v1/fincas/{finca_id}", headers=_auth_headers(member_token)),
        403,
    )
    _assert_error_response(
        client.get("/api/v1/users", headers=_auth_headers(member_token)),
        403,
    )
    _assert_error_response(
        client.get(f"/api/v1/users/{member_id}", headers=_auth_headers(member_token)),
        403,
    )
    _assert_error_response(
        client.post(
            "/api/v1/users",
            headers=_auth_headers(member_token),
            json={
                "name": "No Autorizado",
                "email": f"noauth.{uuid4().hex[:6]}@fincas.example",
                "password": _new_password(),
                "role": "MEMBER",
                "status": "ACTIVE",
            },
        ),
        403,
    )
    _assert_error_response(
        client.put(
            f"/api/v1/users/{member_id}",
            headers=_auth_headers(member_token),
            json={
                "name": "No Autorizado",
                "email": member_email,
                "role": "MEMBER",
                "status": "ACTIVE",
            },
        ),
        403,
    )
    _assert_error_response(
        client.delete(f"/api/v1/users/{member_id}", headers=_auth_headers(member_token)),
        403,
    )

    # --- Permisos de REVIEWER ---
    assert client.get("/api/v1/users", headers=_auth_headers(reviewer_token)).status_code == 200
    assert (
        client.get(f"/api/v1/users/{member_id}", headers=_auth_headers(reviewer_token)).status_code
        == 200
    )
    assert client.get("/api/v1/fincas", headers=_auth_headers(reviewer_token)).status_code == 200
    assert (
        client.get(f"/api/v1/fincas/{finca_id}", headers=_auth_headers(reviewer_token)).status_code
        == 200
    )

    _assert_error_response(
        client.post(
            "/api/v1/fincas",
            headers=_auth_headers(reviewer_token),
            json={
                "nombre": "Finca Prohibida",
                "num_hectareas": "5.00",
                "propietario": "Mateo Valencia",
                "capataz": "Jorge Salazar",
                "departamento": "Antioquia",
                "ciudad": "Jardín",
            },
        ),
        403,
    )
    _assert_error_response(
        client.put(
            f"/api/v1/fincas/{finca_id}",
            headers=_auth_headers(reviewer_token),
            json=update_finca_payload,
        ),
        403,
    )
    _assert_error_response(
        client.delete(f"/api/v1/fincas/{finca_id}", headers=_auth_headers(reviewer_token)),
        403,
    )
    _assert_error_response(
        client.post(
            "/api/v1/users",
            headers=_auth_headers(reviewer_token),
            json={
                "name": "No Autorizado",
                "email": f"rev-blocked.{uuid4().hex[:6]}@fincas.example",
                "password": _new_password(),
                "role": "MEMBER",
                "status": "ACTIVE",
            },
        ),
        403,
    )
    _assert_error_response(
        client.put(
            f"/api/v1/users/{member_id}",
            headers=_auth_headers(reviewer_token),
            json={
                "name": "No Autorizado",
                "email": member_email,
                "role": "MEMBER",
                "status": "ACTIVE",
            },
        ),
        403,
    )
    _assert_error_response(
        client.delete(f"/api/v1/users/{member_id}", headers=_auth_headers(reviewer_token)),
        403,
    )

    # --- Validaciones, conflictos y eliminación por ADMIN en /api/v1/fincas ---
    dup_finca_res = client.post(
        "/api/v1/fincas",
        headers=_auth_headers(admin_token),
        json={
            "id": finca_id,
            "nombre": "Finca Duplicada",
            "num_hectareas": "8.00",
            "propietario": "Mateo Valencia",
            "capataz": "Jorge Salazar",
            "departamento": "Antioquia",
            "ciudad": "Jardín",
        },
    )
    _assert_error_response(dup_finca_res, 409)

    for invalid_hectareas in ("0", "-4.50"):
        invalid_finca_res = client.post(
            "/api/v1/fincas",
            headers=_auth_headers(admin_token),
            json={
                "nombre": "Finca Inválida",
                "num_hectareas": invalid_hectareas,
                "propietario": "Mateo Valencia",
                "capataz": "Jorge Salazar",
                "departamento": "Antioquia",
                "ciudad": "Jardín",
            },
        )
        _assert_error_response(invalid_finca_res, 400)

    delete_finca_res = client.delete(
        f"/api/v1/fincas/{finca_id}",
        headers=_auth_headers(admin_token),
    )
    assert delete_finca_res.status_code == 204
    assert delete_finca_res.content == b""

    after_delete_res = client.get(
        f"/api/v1/fincas/{finca_id}",
        headers=_auth_headers(admin_token),
    )
    assert after_delete_res.status_code != 400
    _assert_error_response(after_delete_res, 404)


def test_seed_admin_user_idempotency_and_cli_env_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """seed_admin_user es idempotente y el CLI falla sin variables de entorno obligatorias."""
    db_file = tmp_path / "seed_admin_e2e.db"
    settings = _make_settings(f"sqlite+aiosqlite:///{db_file}")
    admin_email = f"seed.admin.{uuid4().hex[:8]}@fincas.example"
    admin_password = _new_password()

    assert (
        asyncio.run(
            seed_admin_user(
                settings,
                name="Administrador Inicial",
                email=admin_email,
                password=admin_password,
            )
        )
        is True
    )
    assert (
        asyncio.run(
            seed_admin_user(
                settings,
                name="Administrador Inicial",
                email=admin_email,
                password=admin_password,
            )
        )
        is False
    )

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    with pytest.raises(SystemExit) as exc_info:
        seed_admin.main()
    error_text = str(exc_info.value)
    assert "ADMIN_EMAIL" in error_text
    assert "ADMIN_PASSWORD" in error_text

    cli_email = f"cli.admin.{uuid4().hex[:8]}@fincas.example"
    cli_password = _new_password()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'cli_seed.db'}")
    monkeypatch.setenv("JWT_SECRET", secrets.token_urlsafe(32))
    monkeypatch.setenv("ADMIN_NAME", "Administrador CLI")
    monkeypatch.setenv("ADMIN_EMAIL", cli_email)
    monkeypatch.setenv("ADMIN_PASSWORD", cli_password)

    seed_admin.main()
    first_out = capsys.readouterr().out
    assert "creado" in first_out.lower()
    assert cli_password not in first_out

    seed_admin.main()
    second_out = capsys.readouterr().out
    assert "ya existe" in second_out.lower()
    assert cli_password not in second_out
