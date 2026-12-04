"""Pruebas unitarias para los objetos de valor del dominio de usuarios."""

import uuid
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from fincas_backend.domain.constants import (
    USER_EMAIL_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_NAME_MIN_LENGTH,
    USER_PASSWORD_MIN_LENGTH,
)
from fincas_backend.domain.exceptions import (
    InvalidUserEmailException,
    InvalidUserIdException,
    InvalidUserNameException,
    InvalidUserPasswordException,
)
from fincas_backend.domain.value_objects import (
    HashedPassword,
    PlainPassword,
    UserEmail,
    UserId,
    UserName,
)


def test_user_id_generate_creates_distinct_canonical_uuids() -> None:
    """UserId.generate crea identificadores UUID v4 válidos, únicos y en minúsculas."""
    first = UserId.generate()
    second = UserId.generate()

    assert first.value != second.value
    assert str(uuid.UUID(first.value)) == first.value
    assert str(first) == first.value


def test_user_id_normalizes_whitespace_and_uppercase() -> None:
    """UserId recorta espacios y normaliza UUIDs en mayúsculas a minúsculas."""
    raw_uuid = "  550E8400-E29B-41D4-A716-446655440000  "
    user_id = UserId(raw_uuid)

    assert user_id.value == "550e8400-e29b-41d4-a716-446655440000"
    assert str(user_id) == "550e8400-e29b-41d4-a716-446655440000"


@pytest.mark.parametrize("empty_value", ["", "   ", "\t\n", None, 123])
def test_user_id_rejects_empty_or_non_string_values(empty_value: Any) -> None:
    """UserId rechaza valores vacíos, en blanco o que no sean cadenas de texto."""
    with pytest.raises(InvalidUserIdException):
        UserId(empty_value)


@pytest.mark.parametrize("invalid_uuid", ["no-es-uuid", "12345", "550e8400-e29b-41d4-a716"])
def test_user_id_rejects_invalid_uuid_format(invalid_uuid: str) -> None:
    """UserId rechaza cadenas que no correspondan a un UUID válido."""
    with pytest.raises(InvalidUserIdException):
        UserId(invalid_uuid)


def test_user_id_is_immutable() -> None:
    """UserId no permite modificar su valor después de instanciarse."""
    user_id = UserId.generate()

    with pytest.raises(FrozenInstanceError):
        user_id.value = str(uuid.uuid4())  # type: ignore[misc]


def test_user_name_accepts_boundary_lengths_and_trims() -> None:
    """UserName recorta espacios exteriores y acepta longitudes límite válidas."""
    trimmed = UserName("  Ana María  ")
    min_bound = UserName("a" * USER_NAME_MIN_LENGTH)
    max_bound = UserName("b" * USER_NAME_MAX_LENGTH)

    assert trimmed.value == "Ana María"
    assert str(trimmed) == "Ana María"
    assert len(min_bound.value) == USER_NAME_MIN_LENGTH
    assert len(max_bound.value) == USER_NAME_MAX_LENGTH


@pytest.mark.parametrize(
    "invalid_name",
    ["", "   ", None, 99, "ab", f"  {'a' * (USER_NAME_MIN_LENGTH - 1)}  ", "x" * 101],
)
def test_user_name_rejects_empty_and_out_of_range_values(invalid_name: Any) -> None:
    """UserName rechaza valores vacíos, no textuales o fuera del rango permitido."""
    with pytest.raises(InvalidUserNameException):
        UserName(invalid_name)


@pytest.mark.parametrize(
    ("raw_email", "expected"),
    [
        ("  Usuario.Ejemplo+Tag@Dominio.COM  ", "usuario.ejemplo+tag@dominio.com"),
        ("a@b.co", "a@b.co"),
        ("nombre_1-test@sub.dominio.es", "nombre_1-test@sub.dominio.es"),
    ],
)
def test_user_email_normalizes_and_accepts_valid_formats(raw_email: str, expected: str) -> None:
    """UserEmail recorta espacios, convierte a minúsculas y acepta formatos válidos."""
    email = UserEmail(raw_email)

    assert email.value == expected
    assert str(email) == expected


def test_user_email_accepts_exact_max_length_and_rejects_excess() -> None:
    """UserEmail respeta exactamente el límite máximo de 150 caracteres."""
    domain = "@ejemplo.com"
    valid_local = "a" * (USER_EMAIL_MAX_LENGTH - len(domain))
    valid_email = UserEmail(f"{valid_local}{domain}")
    assert len(valid_email.value) == USER_EMAIL_MAX_LENGTH

    too_long_email = f"{valid_local}x{domain}"
    with pytest.raises(InvalidUserEmailException):
        UserEmail(too_long_email)


@pytest.mark.parametrize(
    "invalid_email",
    [
        "",
        "   ",
        None,
        123,
        "sin-arroba",
        "@dominio.com",
        "usuario@",
        "usuario@dominio",
        "usuario@dominio.c",
        "con espacios@dominio.com",
    ],
)
def test_user_email_rejects_empty_and_invalid_formats(invalid_email: Any) -> None:
    """UserEmail rechaza entradas vacías, no textuales o con formato inválido."""
    with pytest.raises(InvalidUserEmailException):
        UserEmail(invalid_email)


def test_plain_password_accepts_valid_secret_and_hides_representation() -> None:
    """PlainPassword recorta espacios exteriores, valida longitud y oculta el secreto."""
    secret = "ClaveSegura123"
    password = PlainPassword(f"  {secret}  ")
    min_password = PlainPassword("x" * USER_PASSWORD_MIN_LENGTH)

    assert password.value == secret
    assert len(min_password.value) == USER_PASSWORD_MIN_LENGTH
    assert str(password) == "PlainPassword('***')"
    assert repr(password) == "PlainPassword('***')"
    assert secret not in str(password)
    assert secret not in repr(password)


@pytest.mark.parametrize(
    "invalid_password",
    ["", "   ", None, 12345678, "1234567", "   1234567   "],
)
def test_plain_password_rejects_empty_and_short_values(invalid_password: Any) -> None:
    """PlainPassword rechaza contraseñas vacías, no textuales o menores a 8 caracteres."""
    with pytest.raises(InvalidUserPasswordException):
        PlainPassword(invalid_password)


def test_hashed_password_accepts_arbitrary_non_empty_hash_and_hides_representation() -> None:
    """HashedPassword acepta hashes no vacíos de cualquier longitud y los oculta en logs."""
    short_hash = "abc"
    bcrypt_hash = "$2b$12$saltsaltsaltsaltsaltsaHashValueHere"

    short_vo = HashedPassword(f"  {short_hash}  ")
    bcrypt_vo = HashedPassword(bcrypt_hash)

    assert short_vo.value == short_hash
    assert bcrypt_vo.value == bcrypt_hash
    assert str(bcrypt_vo) == "HashedPassword('***')"
    assert repr(bcrypt_vo) == "HashedPassword('***')"
    assert bcrypt_hash not in str(bcrypt_vo)
    assert bcrypt_hash not in repr(bcrypt_vo)


@pytest.mark.parametrize("empty_hash", ["", "   ", "\t\n", None, 999])
def test_hashed_password_rejects_empty_values(empty_hash: Any) -> None:
    """HashedPassword rechaza cadenas vacías, en blanco o no textuales."""
    with pytest.raises(InvalidUserPasswordException):
        HashedPassword(empty_hash)
