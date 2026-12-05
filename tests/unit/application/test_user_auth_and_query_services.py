"""Pruebas unitarias para LoginService, GetUserByIdService y ListUsersService."""

import asyncio

import pytest

from fincas_backend.application.dto.command import LoginCommand
from fincas_backend.application.dto.queries import GetUserByIdQuery, ListUsersQuery
from fincas_backend.application.dto.response import AuthTokenResponse, UserResponse
from fincas_backend.application.ports.inbound import (
    GetUserByIdUseCase,
    ListUsersUseCase,
    LoginUseCase,
)
from fincas_backend.application.services import GetUserByIdService, ListUsersService, LoginService
from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import (
    InvalidCredentialsException,
    InvalidUserIdException,
    UserNotFoundException,
)
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.ports.outbound import IssuedToken, TokenPayload
from fincas_backend.domain.value_objects import HashedPassword, PlainPassword, UserEmail, UserId

_UID = "550e8400-e29b-41d4-a716-446655440000"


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


class _FakeTokenProvider:
    def create_access_token(self, user: UserModel) -> IssuedToken:
        return IssuedToken(access_token=f"jwt::{user.id.value}", expires_in=3600)

    def verify_access_token(self, token: str) -> TokenPayload:
        return TokenPayload(UserId(_UID), UserEmail("ana@ej.co"), UserRole.MEMBER)


def _user(status: UserStatus = UserStatus.ACTIVE) -> UserModel:
    return UserModel.from_primitives(
        user_id=_UID,
        name="Ana Gómez",
        email="ana@ej.co",
        password_hash="hash::Clave123",
        role="MEMBER",
        status=status.value,
    )


def test_services_conform_to_inbound_use_case_protocols() -> None:
    """Los servicios implementan estructuralmente sus puertos de entrada UseCase."""
    repo = _FakeUserRepo()
    assert isinstance(LoginService(repo, _FakeHasher(), _FakeTokenProvider()), LoginUseCase)
    assert isinstance(GetUserByIdService(repo), GetUserByIdUseCase)
    assert isinstance(ListUsersService(repo), ListUsersUseCase)


def test_login_service_succeeds_for_active_user() -> None:
    """Emite token y devuelve la respuesta autenticada cuando el usuario está activo."""
    service = LoginService(_FakeUserRepo(_user()), _FakeHasher(), _FakeTokenProvider())
    res = asyncio.run(service.execute(LoginCommand("  ANA@EJ.CO ", "Clave123")))
    assert isinstance(res, AuthTokenResponse)
    assert (res.access_token, res.token_type, res.expires_in) == (f"jwt::{_UID}", "Bearer", 3600)
    assert res.user == UserResponse(_UID, "Ana Gómez", "ana@ej.co", "MEMBER", "ACTIVE")


@pytest.mark.parametrize(
    ("email", "password", "status", "msg_fragment"),
    [
        ("otro@ej.co", "Clave123", UserStatus.ACTIVE, "válidas"),
        ("ana@ej.co", "Incorrecta9", UserStatus.ACTIVE, "válidas"),
        ("ana@ej.co", "Clave123", UserStatus.PENDING, "activa"),
        ("ana@ej.co", "Clave123", UserStatus.INACTIVE, "activa"),
        ("ana@ej.co", "Clave123", UserStatus.BLOCKED, "activa"),
    ],
)
def test_login_service_rejects_invalid_or_inactive_accounts(
    email: str, password: str, status: UserStatus, msg_fragment: str
) -> None:
    """Rechaza credenciales inválidas o usuarios que no están en estado ACTIVE."""
    service = LoginService(_FakeUserRepo(_user(status)), _FakeHasher(), _FakeTokenProvider())
    with pytest.raises(InvalidCredentialsException) as exc_info:
        asyncio.run(service.execute(LoginCommand(email, password)))
    assert msg_fragment in str(exc_info.value)


def test_get_user_by_id_service_returns_user_or_raises_domain_errors() -> None:
    """Retorna el usuario encontrado o lanza error de dominio si falta o es inválido."""
    service = GetUserByIdService(_FakeUserRepo(_user()))
    assert asyncio.run(service.execute(GetUserByIdQuery(_UID))) == UserResponse(
        _UID, "Ana Gómez", "ana@ej.co", "MEMBER", "ACTIVE"
    )
    with pytest.raises(UserNotFoundException):
        asyncio.run(service.execute(GetUserByIdQuery("660e8400-e29b-41d4-a716-446655440000")))
    with pytest.raises(InvalidUserIdException):
        asyncio.run(service.execute(GetUserByIdQuery("id-invalido")))


def test_list_users_service_returns_empty_or_mapped_users() -> None:
    """Devuelve lista vacía o los DTOs de respuesta correspondientes."""
    assert asyncio.run(ListUsersService(_FakeUserRepo()).execute(ListUsersQuery())) == []
    assert asyncio.run(ListUsersService(_FakeUserRepo(_user())).execute(ListUsersQuery())) == [
        UserResponse(_UID, "Ana Gómez", "ana@ej.co", "MEMBER", "ACTIVE")
    ]
