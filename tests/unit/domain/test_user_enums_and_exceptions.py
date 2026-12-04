"""Pruebas unitarias para enumeraciones, excepciones de usuario y pureza del dominio."""

import ast
import sys
from pathlib import Path
from typing import Any

import pytest

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import (
    DomainException,
    InvalidCredentialsException,
    InvalidUserEmailException,
    InvalidUserIdException,
    InvalidUserNameException,
    InvalidUserPasswordException,
    InvalidUserRoleException,
    InvalidUserStatusException,
    UserAlreadyExistsException,
    UserNotFoundException,
)

FORBIDDEN_EXTERNAL_MODULES = {
    "litestar",
    "pydantic",
    "sqlalchemy",
    "asyncpg",
    "uvicorn",
    "jwt",
    "bcrypt",
}


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("ADMIN", UserRole.ADMIN),
        ("MEMBER", UserRole.MEMBER),
        ("REVIEWER", UserRole.REVIEWER),
        ("admin", UserRole.ADMIN),
        ("  member  ", UserRole.MEMBER),
        ("\tReViEwEr\n", UserRole.REVIEWER),
    ],
)
def test_user_role_from_str_accepts_valid_values(raw_value: str, expected: UserRole) -> None:
    """UserRole.from_str normaliza espacios y mayúsculas para valores válidos."""
    assert UserRole.from_str(raw_value) is expected


@pytest.mark.parametrize("invalid_value", ["", "   ", "\t\n", "OWNER", "guest", None, 123])
def test_user_role_from_str_rejects_invalid_values(invalid_value: Any) -> None:
    """UserRole.from_str lanza InvalidUserRoleException ante entradas inválidas."""
    with pytest.raises(InvalidUserRoleException) as exc_info:
        UserRole.from_str(invalid_value)

    assert isinstance(exc_info.value, DomainException)
    assert "rol" in exc_info.value.message.lower()


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("ACTIVE", UserStatus.ACTIVE),
        ("INACTIVE", UserStatus.INACTIVE),
        ("PENDING", UserStatus.PENDING),
        ("BLOCKED", UserStatus.BLOCKED),
        ("active", UserStatus.ACTIVE),
        ("  inactive ", UserStatus.INACTIVE),
        ("\tPeNdInG\n", UserStatus.PENDING),
    ],
)
def test_user_status_from_str_accepts_valid_values(raw_value: str, expected: UserStatus) -> None:
    """UserStatus.from_str normaliza espacios y mayúsculas para valores válidos."""
    assert UserStatus.from_str(raw_value) is expected


@pytest.mark.parametrize("invalid_value", ["", "   ", "\n", "DELETED", "enabled", None, 42])
def test_user_status_from_str_rejects_invalid_values(invalid_value: Any) -> None:
    """UserStatus.from_str lanza InvalidUserStatusException ante entradas inválidas."""
    with pytest.raises(InvalidUserStatusException) as exc_info:
        UserStatus.from_str(invalid_value)

    assert isinstance(exc_info.value, DomainException)
    assert "estado" in exc_info.value.message.lower()


@pytest.mark.parametrize(
    ("exception", "expected_fragments"),
    [
        (InvalidUserIdException.because_empty(), ["identificador", "vacío"]),
        (
            InvalidUserIdException.because_invalid_uuid("bad-uuid"),
            ["UUID", "bad-uuid"],
        ),
        (InvalidUserNameException.because_empty(), ["nombre", "vacío"]),
        (
            InvalidUserNameException.because_length_invalid(2, 100),
            ["nombre", "2", "100"],
        ),
        (InvalidUserEmailException.because_empty(), ["correo", "vacío"]),
        (
            InvalidUserEmailException.because_invalid_format("mal-formato"),
            ["correo", "mal-formato"],
        ),
        (InvalidUserPasswordException.because_empty(), ["contraseña", "vacía"]),
        (
            InvalidUserPasswordException.because_too_short(8),
            ["contraseña", "8"],
        ),
        (InvalidUserRoleException.because_invalid("GUEST"), ["rol", "GUEST"]),
        (InvalidUserStatusException.because_invalid("UNKNOWN"), ["estado", "UNKNOWN"]),
        (
            UserAlreadyExistsException.because_email_exists("ana@ejemplo.com"),
            ["correo", "ana@ejemplo.com"],
        ),
        (
            UserNotFoundException.because_id_not_found("user-123"),
            ["usuario", "user-123"],
        ),
        (
            InvalidCredentialsException.because_invalid_credentials(),
            ["credenciales", "válidas"],
        ),
        (
            InvalidCredentialsException.because_user_not_active(),
            ["cuenta", "activa"],
        ),
    ],
)
def test_user_exception_factories_inherit_domain_exception_with_spanish_messages(
    exception: DomainException,
    expected_fragments: list[str],
) -> None:
    """Todas las excepciones de usuario heredan de DomainException con mensajes en español."""
    assert isinstance(exception, DomainException)
    assert exception.message == str(exception)
    for fragment in expected_fragments:
        assert fragment in exception.message


def test_domain_layer_has_no_external_framework_imports() -> None:
    """Todos los módulos de dominio usan únicamente Python estándar y código del dominio."""
    domain_dir = Path(__file__).resolve().parents[3] / "src" / "fincas_backend" / "domain"
    domain_files = sorted(domain_dir.rglob("*.py"))
    assert domain_files, "Debe existir al menos un archivo Python en la capa de dominio."

    for file_path in domain_files:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            imported_roots: list[str] = []
            if isinstance(node, ast.Import):
                imported_roots.extend(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_roots.append(node.module.split(".")[0])

            for root_module in imported_roots:
                assert root_module not in FORBIDDEN_EXTERNAL_MODULES, (
                    f"Importación prohibida '{root_module}' detectada en {file_path}"
                )
                assert root_module == "fincas_backend" or root_module in sys.stdlib_module_names, (
                    f"Dependencia externa no permitida '{root_module}' en {file_path}"
                )
