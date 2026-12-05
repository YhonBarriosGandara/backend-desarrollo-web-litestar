"""Pruebas unitarias para los servicios de escritura de usuarios."""

import asyncio

import pytest

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    DeleteUserCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.response import UserResponse
from fincas_backend.application.ports.inbound import (
    CreateUserUseCase,
    DeleteUserUseCase,
    RegisterUserUseCase,
    UpdateUserUseCase,
)
from fincas_backend.application.services import (
    CreateUserService,
    DeleteUserService,
    RegisterUserService,
    UpdateUserService,
)
from fincas_backend.domain.exceptions import UserAlreadyExistsException, UserNotFoundException
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.value_objects import HashedPassword, PlainPassword, UserEmail, UserId

_UID_1 = "550e8400-e29b-41d4-a716-446655440000"
_UID_2 = "660e8400-e29b-41d4-a716-446655440000"
_UID_MISSING = "770e8400-e29b-41d4-a716-446655440000"
_run = asyncio.run


class _FakeUserRepo:
    def __init__(self, *users: UserModel) -> None:
        self._users = {u.id.value: u for u in users}

    async def save(self, user: UserModel) -> UserModel:
        self._users[user.id.value] = user
        return user

    async def update(self, user: UserModel) -> UserModel:
        self._users[user.id.value] = user
        return user

    async def get_by_id(self, user_id: UserId) -> UserModel | None:
        return self._users.get(user_id.value)

    async def get_by_email(self, email: UserEmail) -> UserModel | None:
        return next((u for u in self._users.values() if u.email == email), None)

    async def list_all(self) -> list[UserModel]:
        return list(self._users.values())

    async def delete(self, user_id: UserId) -> bool:
        return self._users.pop(user_id.value, None) is not None


class _FakeHasher:
    def hash(self, plain_password: PlainPassword) -> HashedPassword:
        return HashedPassword(f"hash::{plain_password.value}")

    def verify(self, plain_password: PlainPassword, hashed_password: HashedPassword) -> bool:
        return hashed_password.value == f"hash::{plain_password.value}"


def _user(uid: str = _UID_1, email: str = "ana@ej.co") -> UserModel:
    return UserModel.from_primitives(
        user_id=uid,
        name="Ana",
        email=email,
        password_hash="hash::Original1",
        role="MEMBER",
        status="ACTIVE",
    )


def test_write_services_conform_to_inbound_use_case_protocols() -> None:
    """Los servicios de escritura implementan estructuralmente sus protocolos UseCase."""
    repo, hasher = _FakeUserRepo(), _FakeHasher()
    assert isinstance(RegisterUserService(repo, hasher), RegisterUserUseCase)
    assert isinstance(CreateUserService(repo, hasher), CreateUserUseCase)
    assert isinstance(UpdateUserService(repo, hasher), UpdateUserUseCase)
    assert isinstance(DeleteUserService(repo), DeleteUserUseCase)


def test_register_user_creates_active_member_and_rejects_duplicate() -> None:
    """Registra usuario MEMBER/ACTIVE con hash y rechaza correo electrónico duplicado."""
    repo = _FakeUserRepo()
    svc = RegisterUserService(repo, _FakeHasher())
    res = _run(svc.execute(RegisterUserCommand("Ana Gómez", " ANA@EJ.CO ", "Clave123")))
    assert isinstance(res, UserResponse)
    assert (res.email, res.role, res.status) == ("ana@ej.co", "MEMBER", "ACTIVE")
    saved = _run(repo.get_by_id(UserId(res.id)))
    assert saved is not None and saved.password.value == "hash::Clave123"
    with pytest.raises(UserAlreadyExistsException):
        _run(svc.execute(RegisterUserCommand("Otra", "ana@ej.co", "Clave123")))


def test_create_user_applies_role_default_pending_and_rejects_duplicate() -> None:
    """Crea usuario con rol/estado explícitos (PENDING por defecto) y rechaza duplicado."""
    svc, crt = CreateUserService(_FakeUserRepo(), _FakeHasher()), CreateUserCommand
    pending = _run(svc.execute(crt("Luis", "luis@ej.co", "Clave123", "ADMIN")))
    active = _run(svc.execute(crt("Eva", "eva@ej.co", "Clave123", "REVIEWER", "ACTIVE", _UID_2)))
    assert (pending.role, pending.status) == ("ADMIN", "PENDING")
    assert (active.id, active.role, active.status) == (_UID_2, "REVIEWER", "ACTIVE")
    with pytest.raises(UserAlreadyExistsException):
        _run(svc.execute(crt("Dup", "LUIS@EJ.CO", "Clave123", "MEMBER")))


def test_update_user_checks_email_uniqueness_password_and_missing_id() -> None:
    """Actualiza perfil, permite mismo correo, rechaza ajeno o faltante y gestiona clave."""
    repo = _FakeUserRepo(_user(_UID_1, "ana@ej.co"), _user(_UID_2, "luis@ej.co"))
    svc, upd = UpdateUserService(repo, _FakeHasher()), UpdateUserCommand
    kept_none = _run(svc.execute(upd(_UID_1, "Ana M", "ANA@EJ.CO", "REVIEWER", "ACTIVE")))
    kept_blank = _run(svc.execute(upd(_UID_1, "Ana M", "ana@ej.co", "MEMBER", "INACTIVE", "  ")))
    assert (kept_none.role, kept_blank.status) == ("REVIEWER", "INACTIVE")
    stored = _run(repo.get_by_id(UserId(_UID_1)))
    assert stored is not None and stored.password.value == "hash::Original1"

    rehashed = _run(svc.execute(upd(_UID_1, "Ana M", "ana@ej.co", "ADMIN", "ACTIVE", "Nueva123")))
    stored_new = _run(repo.get_by_id(UserId(_UID_1)))
    assert rehashed.role == "ADMIN" and stored_new is not None
    assert stored_new.password.value == "hash::Nueva123"

    with pytest.raises(UserAlreadyExistsException):
        _run(svc.execute(upd(_UID_1, "Ana", "luis@ej.co", "ADMIN", "ACTIVE")))
    with pytest.raises(UserNotFoundException):
        _run(svc.execute(upd(_UID_MISSING, "X", "x@ej.co", "MEMBER", "ACTIVE")))


def test_delete_user_removes_existing_or_raises_not_found() -> None:
    """Elimina un usuario existente y lanza UserNotFoundException cuando no existe."""
    repo = _FakeUserRepo(_user(_UID_1))
    svc = DeleteUserService(repo)
    assert _run(svc.execute(DeleteUserCommand(_UID_1))) is None
    assert _run(repo.get_by_id(UserId(_UID_1))) is None
    with pytest.raises(UserNotFoundException):
        _run(svc.execute(DeleteUserCommand(_UID_1)))
