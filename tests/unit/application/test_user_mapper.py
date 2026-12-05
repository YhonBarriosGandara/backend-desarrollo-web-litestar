"""Pruebas unitarias para DTOs request/response y UserApplicationMapper."""

from dataclasses import replace
from datetime import UTC, datetime

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.request import (
    CreateUserRequest,
    LoginRequest,
    RegisterUserRequest,
    UpdateUserRequest,
)
from fincas_backend.application.dto.response import AuthTokenResponse, UserResponse
from fincas_backend.application.mappers import UserApplicationMapper
from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.ports.outbound import IssuedToken, PasswordHasherPort
from fincas_backend.domain.value_objects import HashedPassword, PlainPassword


class _FakeHasher:
    def hash(self, plain_password: PlainPassword) -> HashedPassword:
        return HashedPassword(f"hash::{plain_password.value}")

    def verify(self, plain_password: PlainPassword, hashed_password: HashedPassword) -> bool:
        return hashed_password.value == f"hash::{plain_password.value}"


_UID = "550e8400-e29b-41d4-a716-446655440000"
_HASHER = _FakeHasher()
_M = UserApplicationMapper


def test_request_to_command_and_secret_repr() -> None:
    """Convierte solicitudes a comandos y oculta contraseñas en repr."""
    reg = RegisterUserRequest("Ana", "ana@ej.co", "Clave123")
    crt = CreateUserRequest("Luis", "luis@ej.co", "Clave123", "ADMIN")
    upd = UpdateUserRequest("Luis M", "luis@ej.co", "REVIEWER", "ACTIVE")
    upd_pw = UpdateUserRequest("Luis M", "luis@ej.co", "REVIEWER", "ACTIVE", "Clave123")
    log = LoginRequest("ana@ej.co", "Clave123")

    assert _M.to_register_command(reg) == RegisterUserCommand("Ana", "ana@ej.co", "Clave123")
    assert _M.to_create_command(crt, user_id=_UID) == CreateUserCommand(
        "Luis", "luis@ej.co", "Clave123", "ADMIN", "PENDING", _UID
    )
    assert _M.to_update_command(_UID, upd) == UpdateUserCommand(
        _UID, "Luis M", "luis@ej.co", "REVIEWER", "ACTIVE", None
    )
    assert _M.to_update_command(_UID, upd_pw).password == "Clave123"
    assert _M.to_login_command(log) == LoginCommand("ana@ej.co", "Clave123")
    assert all("Clave123" not in repr(r) for r in (reg, crt, upd_pw, log))


def test_from_register_and_create_commands_to_model() -> None:
    """Registra como MEMBER/ACTIVE y crea usuarios con UUID explícito o generado."""
    assert isinstance(_HASHER, PasswordHasherPort)
    reg = _M.from_register_command_to_model(
        RegisterUserCommand("  Ana  ", "ANA@EJ.CO", "Clave123"), _HASHER
    )
    exp = _M.from_create_command_to_model(
        CreateUserCommand("Luis", "luis@ej.co", "Clave123", "admin", "active", _UID), _HASHER
    )
    gen = _M.from_create_command_to_model(
        CreateUserCommand("Eva", "eva@ej.co", "Clave123", "reviewer"), _HASHER
    )
    assert (reg.role, reg.status) == (UserRole.MEMBER, UserStatus.ACTIVE)
    assert reg.email.value == "ana@ej.co" and reg.password.value == "hash::Clave123"
    assert (exp.id.value, exp.role, exp.status) == (_UID, UserRole.ADMIN, UserStatus.ACTIVE)
    assert gen.id.value != _UID
    assert (gen.role, gen.status) == (UserRole.REVIEWER, UserStatus.PENDING)


def test_from_update_command_to_model_password_handling() -> None:
    """Preserva el hash si password es None o blanco y recifra cuando se envía."""
    base = _M.from_create_command_to_model(
        CreateUserCommand("Ana", "ana@ej.co", "Original1", "MEMBER", "ACTIVE"), _HASHER
    )
    uid = base.id.value
    kept_none = _M.from_update_command_to_model(
        UpdateUserCommand(uid, "Ana M", "ana@ej.co", "REVIEWER", "ACTIVE"), base, _HASHER
    )
    kept_blank = _M.from_update_command_to_model(
        UpdateUserCommand(uid, "Ana M", "ana@ej.co", "MEMBER", "INACTIVE", "  "), base, _HASHER
    )
    rehashed = _M.from_update_command_to_model(
        UpdateUserCommand(uid, "Ana M", "ana@ej.co", "ADMIN", "ACTIVE", "Nueva123"), base, _HASHER
    )
    assert kept_none.password == base.password and kept_blank.password == base.password
    assert rehashed.password.value == "hash::Nueva123" and rehashed.id == base.id


def test_to_response_and_to_auth_response_hide_secrets() -> None:
    """Las respuestas nunca exponen contraseñas/hashes y ocultan access_token en repr."""
    created = datetime(2026, 3, 1, 10, 0, tzinfo=UTC)
    cmd = CreateUserCommand("Ana", "ana@ej.co", "Secreto1", "ADMIN", "ACTIVE", _UID)
    model = replace(_M.from_create_command_to_model(cmd, _HASHER), created_at=created)
    user_resp = _M.to_response(model)
    auth_resp = _M.to_auth_response(IssuedToken("jwt-sec", 3600), model)

    assert isinstance(user_resp, UserResponse) and isinstance(auth_resp, AuthTokenResponse)
    assert user_resp.created_at == created and not hasattr(user_resp, "password")
    assert "hash::Secreto1" not in repr(user_resp) and "hash::Secreto1" not in repr(auth_resp)
    assert "jwt-sec" not in repr(auth_resp) and auth_resp.access_token == "jwt-sec"
    assert auth_resp.user == user_resp
