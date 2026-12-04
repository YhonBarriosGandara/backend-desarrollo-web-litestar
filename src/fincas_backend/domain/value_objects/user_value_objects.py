"""Objetos de valor inmutables de dominio para la entidad de usuario."""

import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Self

from fincas_backend.domain.constants import (
    USER_EMAIL_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
    USER_NAME_MIN_LENGTH,
    USER_PASSWORD_MIN_LENGTH,
)
from fincas_backend.domain.exceptions import (
    DomainException,
    InvalidUserEmailException,
    InvalidUserIdException,
    InvalidUserNameException,
    InvalidUserPasswordException,
)

_EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def _require_non_empty_str(
    value: str,
    on_empty: Callable[[], DomainException],
) -> str:
    if not isinstance(value, str):
        raise on_empty()

    stripped = value.strip()
    if not stripped:
        raise on_empty()

    return stripped


@dataclass(frozen=True, slots=True)
class UserId:
    """Identificador único inmutable basado en UUID para un usuario."""

    value: str

    def __post_init__(self) -> None:
        """Validar el formato UUID y normalizar el valor en minúsculas."""
        stripped = _require_non_empty_str(self.value, InvalidUserIdException.because_empty)
        try:
            normalized = str(uuid.UUID(stripped))
        except ValueError as exc:
            raise InvalidUserIdException.because_invalid_uuid(stripped) from exc
        object.__setattr__(self, "value", normalized)

    @classmethod
    def generate(cls) -> Self:
        """Generar un nuevo identificador de usuario UUID v4."""
        return cls(str(uuid.uuid4()))

    def __str__(self) -> str:
        """Devolver la representación textual del identificador."""
        return self.value


@dataclass(frozen=True, slots=True)
class UserName:
    """Nombre de usuario validado y normalizado."""

    value: str

    def __post_init__(self) -> None:
        """Recortar espacios y validar los límites de longitud del nombre."""
        normalized = _require_non_empty_str(self.value, InvalidUserNameException.because_empty)
        if not (USER_NAME_MIN_LENGTH <= len(normalized) <= USER_NAME_MAX_LENGTH):
            raise InvalidUserNameException.because_length_invalid(
                USER_NAME_MIN_LENGTH,
                USER_NAME_MAX_LENGTH,
            )
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        """Devolver el nombre normalizado del usuario."""
        return self.value


@dataclass(frozen=True, slots=True)
class UserEmail:
    """Correo electrónico validado y normalizado en minúsculas."""

    value: str

    def __post_init__(self) -> None:
        """Normalizar el correo electrónico y validar su longitud y formato."""
        normalized = _require_non_empty_str(
            self.value, InvalidUserEmailException.because_empty
        ).lower()
        if len(normalized) > USER_EMAIL_MAX_LENGTH or not _EMAIL_REGEX.fullmatch(normalized):
            raise InvalidUserEmailException.because_invalid_format(normalized)
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        """Devolver el correo electrónico normalizado."""
        return self.value


@dataclass(frozen=True, slots=True)
class PlainPassword:
    """Contraseña en texto plano validada previo al proceso de cifrado."""

    value: str = field(repr=False)

    def __post_init__(self) -> None:
        """Recortar espacios exteriores y validar la longitud mínima."""
        normalized = _require_non_empty_str(self.value, InvalidUserPasswordException.because_empty)
        if len(normalized) < USER_PASSWORD_MIN_LENGTH:
            raise InvalidUserPasswordException.because_too_short(USER_PASSWORD_MIN_LENGTH)
        object.__setattr__(self, "value", normalized)

    def __repr__(self) -> str:
        """Ocultar el secreto en texto plano al depurar o registrar."""
        return "PlainPassword('***')"

    def __str__(self) -> str:
        """Ocultar el secreto en texto plano en representaciones textuales."""
        return "PlainPassword('***')"


@dataclass(frozen=True, slots=True)
class HashedPassword:
    """Contraseña ya cifrada representada como objeto de valor inmutable."""

    value: str = field(repr=False)

    def __post_init__(self) -> None:
        """Validar que la cadena de hash almacenada no esté vacía."""
        stripped = _require_non_empty_str(self.value, InvalidUserPasswordException.because_empty)
        object.__setattr__(self, "value", stripped)

    def __repr__(self) -> str:
        """Ocultar el hash de contraseña al depurar o registrar."""
        return "HashedPassword('***')"

    def __str__(self) -> str:
        """Ocultar el hash de contraseña en representaciones textuales."""
        return "HashedPassword('***')"
