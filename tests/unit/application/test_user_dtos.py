"""Pruebas unitarias para los DTOs de comandos y consultas de usuarios."""

import ast
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    DeleteUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.queries import GetUserByIdQuery, ListUsersQuery

FORBIDDEN = {"litestar", "pydantic", "sqlalchemy", "asyncpg", "uvicorn", "jwt", "bcrypt"}


def test_user_commands_defaults_and_secret_repr() -> None:
    """Los comandos aplican valores por defecto y ocultan contraseñas en repr."""
    register = RegisterUserCommand("Ana Gómez", "ana@ejemplo.com", "Secreto123")
    created = CreateUserCommand("Luis", "luis@ejemplo.com", "Secreto123", "ADMIN")
    updated = UpdateUserCommand("u-1", "Luis", "luis@ejemplo.com", "MEMBER", "ACTIVE")
    updated_pw = UpdateUserCommand("u-1", "Luis", "luis@e.co", "MEMBER", "ACTIVE", "Secreto123")
    deleted = DeleteUserCommand("u-1")
    login = LoginCommand("ana@ejemplo.com", "Secreto123")

    assert (created.status, created.user_id) == ("PENDING", None)
    assert updated.password is None
    assert updated_pw.password == "Secreto123"
    assert (deleted.user_id, login.email) == ("u-1", "ana@ejemplo.com")
    for dto in (register, created, updated_pw, login):
        assert "Secreto123" not in repr(dto)


def test_user_queries_and_immutability() -> None:
    """Los comandos y consultas son inmutables y preservan sus atributos."""
    query_by_id = GetUserByIdQuery("u-1")
    list_query = ListUsersQuery()
    command = CreateUserCommand("Ana", "ana@ejemplo.com", "Secreto123", "MEMBER")

    assert query_by_id.user_id == "u-1"
    assert isinstance(list_query, ListUsersQuery)

    with pytest.raises(FrozenInstanceError):
        command.role = "ADMIN"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        query_by_id.user_id = "u-2"  # type: ignore[misc]


def test_application_layer_has_no_external_framework_imports() -> None:
    """Ningún archivo en application/ importa frameworks o librerías externas."""
    app_dir = Path(__file__).resolve().parents[3] / "src" / "fincas_backend" / "application"
    py_files = list(app_dir.rglob("*.py"))
    assert py_files

    for path in py_files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules = [node.module.split(".")[0]]
            else:
                continue
            assert not FORBIDDEN.intersection(modules), f"Import prohibido en {path}"
