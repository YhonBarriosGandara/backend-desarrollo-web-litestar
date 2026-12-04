"""DTOs de solicitud de aplicación para la gestión de usuarios y autenticación."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RegisterUserRequest:
    """Solicitud de registro público de un usuario."""

    name: str
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class CreateUserRequest:
    """Solicitud administrativa para crear un usuario."""

    name: str
    email: str
    password: str = field(repr=False)
    role: str
    status: str = "PENDING"


@dataclass(frozen=True, slots=True)
class UpdateUserRequest:
    """Solicitud para actualizar los datos de un usuario."""

    name: str
    email: str
    role: str
    status: str
    password: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class LoginRequest:
    """Solicitud de inicio de sesión con credenciales."""

    email: str
    password: str = field(repr=False)
