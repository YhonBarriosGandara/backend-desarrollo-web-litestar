"""Consultas de aplicación para la lectura de usuarios."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetUserByIdQuery:
    """Consulta para obtener un usuario por su identificador."""

    user_id: str


@dataclass(frozen=True, slots=True)
class ListUsersQuery:
    """Consulta para listar todos los usuarios registrados."""
