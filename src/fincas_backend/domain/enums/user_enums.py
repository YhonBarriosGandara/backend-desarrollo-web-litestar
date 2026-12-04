"""Enumeraciones de dominio relacionadas con los usuarios."""

from collections.abc import Callable
from enum import StrEnum
from typing import Self

from fincas_backend.domain.exceptions.base import DomainException
from fincas_backend.domain.exceptions.user_exceptions import (
    InvalidUserRoleException,
    InvalidUserStatusException,
)


def _parse_str_enum[EnumT: StrEnum](
    enum_cls: type[EnumT],
    value: str,
    on_invalid: Callable[[str], DomainException],
) -> EnumT:
    if not isinstance(value, str):
        raise on_invalid(str(value))

    normalized = value.strip().upper()
    if not normalized:
        raise on_invalid(value)

    try:
        return enum_cls(normalized)
    except ValueError as exc:
        raise on_invalid(value) from exc


class UserRole(StrEnum):
    """Roles válidos asignables a un usuario dentro del sistema."""

    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    REVIEWER = "REVIEWER"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Normalizar y validar una cadena de texto hacia un rol de usuario."""
        return _parse_str_enum(cls, value, InvalidUserRoleException.because_invalid)


class UserStatus(StrEnum):
    """Estados posibles del ciclo de vida de un usuario."""

    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    PENDING = "PENDING"
    BLOCKED = "BLOCKED"

    @classmethod
    def from_str(cls, value: str) -> Self:
        """Normalizar y validar una cadena de texto hacia un estado de usuario."""
        return _parse_str_enum(cls, value, InvalidUserStatusException.because_invalid)
