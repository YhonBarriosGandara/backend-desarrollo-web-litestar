"""Comandos de aplicación para la gestión de usuarios y autenticación."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class RegisterUserCommand:
    """Datos de entrada para el registro público de un usuario."""

    name: str
    email: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class CreateUserCommand:
    """Datos de entrada para crear un usuario desde administración."""

    name: str
    email: str
    password: str = field(repr=False)
    role: str
    status: str = "PENDING"
    user_id: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateUserCommand:
    """Datos de entrada para actualizar los atributos de un usuario."""

    user_id: str
    name: str
    email: str
    role: str
    status: str
    password: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class DeleteUserCommand:
    """Datos de entrada para eliminar un usuario por su identificador."""

    user_id: str


@dataclass(frozen=True, slots=True)
class LoginCommand:
    """Credenciales de entrada para autenticar a un usuario."""

    email: str
    password: str = field(repr=False)
