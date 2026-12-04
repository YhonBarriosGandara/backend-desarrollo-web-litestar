"""Pruebas unitarias para UserModel y los puertos de salida de usuario y autenticación."""

import asyncio
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from typing import Any

import pytest

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import (
    InvalidUserEmailException,
    InvalidUserIdException,
    InvalidUserNameException,
    InvalidUserPasswordException,
    InvalidUserRoleException,
    InvalidUserStatusException,
)
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.ports.outbound import (
    IssuedToken,
    PasswordHasherPort,
    TokenPayload,
    TokenProviderPort,
    UserRepositoryPort,
)
from fincas_backend.domain.value_objects import (
    HashedPassword,
    PlainPassword,
    UserEmail,
    UserId,
    UserName,
)


class _FakeUserRepository:
    """Repositorio en memoria mínimo para validar conformidad estructural."""

    def __init__(self) -> None:
        self._storage: dict[str, UserModel] = {}

    async def save(self, user: UserModel) -> UserModel:
        self._storage[user.id.value] = user
        return user

    async def update(self, user: UserModel) -> UserModel:
        self._storage[user.id.value] = user
        return user

    async def get_by_id(self, user_id: UserId) -> UserModel | None:
        return self._storage.get(user_id.value)

    async def get_by_email(self, email: UserEmail) -> UserModel | None:
        for stored in self._storage.values():
            if stored.email == email:
                return stored
        return None

    async def list_all(self) -> list[UserModel]:
        return list(self._storage.values())

    async def delete(self, user_id: UserId) -> bool:
        return self._storage.pop(user_id.value, None) is not None


class _IncompleteUserRepository:
    """Implementación incompleta usada para verificar el rechazo del protocolo."""

    async def save(self, user: UserModel) -> UserModel:
        return user


class _FakePasswordHasher:
    """Implementación ficticia de cifrado para pruebas de protocolo."""

    def hash(self, plain_password: PlainPassword) -> HashedPassword:
        return HashedPassword(f"hashed::{plain_password.value}")

    def verify(self, plain_password: PlainPassword, hashed_password: HashedPassword) -> bool:
        return hashed_password.value == f"hashed::{plain_password.value}"


class _FakeTokenProvider:
    """Implementación ficticia de proveedor de tokens para pruebas de protocolo."""

    def create_access_token(self, user: UserModel) -> IssuedToken:
        return IssuedToken(access_token=f"token-for-{user.id.value}", expires_in=3600)

    def verify_access_token(self, token: str) -> TokenPayload:
        user_id = token.removeprefix("token-for-")
        return TokenPayload(
            user_id=UserId(user_id),
            email=UserEmail("ana@ejemplo.com"),
            role=UserRole.MEMBER,
        )


def _build_user(
    *,
    status: UserStatus = UserStatus.PENDING,
    role: UserRole = UserRole.MEMBER,
    password_hash: str = "$2b$12$hashSecretoMuyLargoDePrueba0123456789",
) -> UserModel:
    return UserModel.create(
        name=UserName("Ana Gómez"),
        email=UserEmail("ana@ejemplo.com"),
        password=HashedPassword(password_hash),
        role=role,
        status=status,
    )


def test_user_model_create_generates_uuid_and_applies_defaults() -> None:
    """UserModel.create genera un UUID automático y asigna rol y estado por defecto."""
    first = _build_user()
    second = _build_user()

    assert first.id != second.id
    assert first.role is UserRole.MEMBER
    assert first.status is UserStatus.PENDING
    assert first.created_at is None
    assert first.updated_at is None


def test_user_model_create_accepts_explicit_id_role_status_and_is_immutable() -> None:
    """UserModel.create respeta valores explícitos y produce instancias inmutables."""
    explicit_id = UserId("550e8400-e29b-41d4-a716-446655440000")
    user = UserModel.create(
        user_id=explicit_id,
        name=UserName("Carlos Ruiz"),
        email=UserEmail("carlos@ejemplo.com"),
        password=HashedPassword("$2b$12$otraClaveCifrada"),
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
    )

    assert user.id == explicit_id
    assert user.role is UserRole.ADMIN
    assert user.status is UserStatus.ACTIVE

    with pytest.raises(FrozenInstanceError):
        user.status = UserStatus.BLOCKED  # type: ignore[misc]


def test_user_model_from_primitives_normalizes_and_preserves_timestamps() -> None:
    """UserModel.from_primitives valida, normaliza y conserva marcas temporales."""
    created = datetime(2026, 1, 10, 12, 0, tzinfo=UTC)
    updated = datetime(2026, 1, 11, 15, 30, tzinfo=UTC)

    user = UserModel.from_primitives(
        user_id="  550E8400-E29B-41D4-A716-446655440000  ",
        name="  María López  ",
        email="  MARIA.LOPEZ@EJEMPLO.COM  ",
        password_hash="  $2b$12$hashNormalizado  ",
        role=" reviewer ",
        status=" active ",
        created_at=created,
        updated_at=updated,
    )

    assert user.id.value == "550e8400-e29b-41d4-a716-446655440000"
    assert user.name.value == "María López"
    assert user.email.value == "maria.lopez@ejemplo.com"
    assert user.password.value == "$2b$12$hashNormalizado"
    assert user.role is UserRole.REVIEWER
    assert user.status is UserStatus.ACTIVE
    assert user.created_at == created
    assert user.updated_at == updated


@pytest.mark.parametrize(
    ("overrides", "expected_exception"),
    [
        ({"user_id": "uuid-invalido"}, InvalidUserIdException),
        ({"name": "ab"}, InvalidUserNameException),
        ({"email": "correo-sin-formato"}, InvalidUserEmailException),
        ({"password_hash": "   "}, InvalidUserPasswordException),
        ({"role": "SUPERADMIN"}, InvalidUserRoleException),
        ({"status": "ARCHIVED"}, InvalidUserStatusException),
    ],
)
def test_user_model_from_primitives_rejects_invalid_values(
    overrides: dict[str, Any],
    expected_exception: type[Exception],
) -> None:
    """UserModel.from_primitives propaga las excepciones de dominio ante datos inválidos."""
    valid_payload: dict[str, Any] = {
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "María López",
        "email": "maria@ejemplo.com",
        "password_hash": "$2b$12$hashValido",
        "role": "MEMBER",
        "status": "PENDING",
    }
    valid_payload.update(overrides)

    with pytest.raises(expected_exception):
        UserModel.from_primitives(**valid_payload)


def test_user_model_status_transitions_and_is_active() -> None:
    """Las transiciones de estado devuelven copias nuevas sin mutar la instancia original."""
    pending_user = _build_user(status=UserStatus.PENDING)
    assert pending_user.is_active() is False

    active_user = pending_user.activate()
    assert active_user.status is UserStatus.ACTIVE
    assert active_user.is_active() is True
    assert pending_user.status is UserStatus.PENDING

    inactive_user = active_user.deactivate()
    assert inactive_user.status is UserStatus.INACTIVE
    assert inactive_user.is_active() is False

    blocked_user = active_user.block()
    assert blocked_user.status is UserStatus.BLOCKED
    assert blocked_user.is_active() is False


def test_user_model_update_profile_keeps_identity_and_handles_optional_password() -> None:
    """update_profile conserva id y created_at y solo reemplaza la contraseña si se indica."""
    created = datetime(2026, 2, 1, 9, 0, tzinfo=UTC)
    updated = datetime(2026, 2, 2, 10, 0, tzinfo=UTC)
    original_password = HashedPassword("$2b$12$hashOriginal")

    original = UserModel(
        id=UserId("550e8400-e29b-41d4-a716-446655440000"),
        name=UserName("Ana Gómez"),
        email=UserEmail("ana@ejemplo.com"),
        password=original_password,
        role=UserRole.MEMBER,
        status=UserStatus.PENDING,
        created_at=created,
        updated_at=updated,
    )

    without_password = original.update_profile(
        name=UserName("Ana Gómez Pérez"),
        email=UserEmail("ana.perez@ejemplo.com"),
        role=UserRole.REVIEWER,
        status=UserStatus.ACTIVE,
    )

    assert without_password.id == original.id
    assert without_password.created_at == created
    assert without_password.updated_at == updated
    assert without_password.name.value == "Ana Gómez Pérez"
    assert without_password.email.value == "ana.perez@ejemplo.com"
    assert without_password.role is UserRole.REVIEWER
    assert without_password.status is UserStatus.ACTIVE
    assert without_password.password == original_password

    new_password = HashedPassword("$2b$12$nuevoHashSeguro")
    with_password = original.update_profile(
        name=UserName("Ana Gómez Pérez"),
        email=UserEmail("ana.perez@ejemplo.com"),
        role=UserRole.ADMIN,
        status=UserStatus.INACTIVE,
        password=new_password,
    )

    assert with_password.id == original.id
    assert with_password.created_at == created
    assert with_password.password == new_password
    assert original.password == original_password


def test_user_model_repr_and_str_never_expose_password_hash() -> None:
    """repr(user) y str(user) nunca exponen el hash subyacente de la contraseña."""
    raw_hash = "$2b$12$SecRetoHashQueNuncaDebeFiltrarse12345"
    user = _build_user(password_hash=raw_hash)

    assert raw_hash not in repr(user)
    assert raw_hash not in str(user)
    assert "HashedPassword('***')" in repr(user)
    assert "HashedPassword('***')" in str(user)


def test_issued_token_masks_secret_in_repr_and_token_payload_is_immutable() -> None:
    """IssuedToken oculta el token de acceso en repr y TokenPayload es inmutable."""
    raw_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.secreto.firma"
    issued = IssuedToken(access_token=raw_token, expires_in=1800)

    assert issued.access_token == raw_token
    assert issued.expires_in == 1800
    assert issued.token_type == "Bearer"
    assert raw_token not in repr(issued)
    assert raw_token not in str(issued)
    assert "access_token='***'" in repr(issued)

    payload = TokenPayload(
        user_id=UserId("550e8400-e29b-41d4-a716-446655440000"),
        email=UserEmail("ana@ejemplo.com"),
        role=UserRole.ADMIN,
    )
    with pytest.raises(FrozenInstanceError):
        payload.role = UserRole.MEMBER  # type: ignore[misc]


def test_outbound_ports_runtime_protocol_conformance() -> None:
    """Los puertos de salida validan conformidad estructural en tiempo de ejecución."""
    repo = _FakeUserRepository()
    hasher = _FakePasswordHasher()
    token_provider = _FakeTokenProvider()
    incomplete_repo = _IncompleteUserRepository()

    assert isinstance(repo, UserRepositoryPort)
    assert isinstance(hasher, PasswordHasherPort)
    assert isinstance(token_provider, TokenProviderPort)
    assert not isinstance(incomplete_repo, UserRepositoryPort)

    plain = PlainPassword("ClaveSegura123")
    hashed = hasher.hash(plain)
    assert hasher.verify(plain, hashed) is True

    user = UserModel.create(
        name=UserName("Ana Gómez"),
        email=UserEmail("ana@ejemplo.com"),
        password=hashed,
    )

    async def _exercise_repository() -> None:
        saved = await repo.save(user)
        assert await repo.get_by_id(saved.id) == saved
        assert await repo.get_by_email(saved.email) == saved
        activated = saved.activate()
        updated = await repo.update(activated)
        assert updated.is_active() is True
        assert await repo.list_all() == [updated]
        assert await repo.delete(updated.id) is True
        assert await repo.delete(updated.id) is False

    asyncio.run(_exercise_repository())

    issued = token_provider.create_access_token(user)
    decoded = token_provider.verify_access_token(issued.access_token)
    assert decoded.user_id == user.id
    assert decoded.email == user.email
    assert decoded.role is UserRole.MEMBER
