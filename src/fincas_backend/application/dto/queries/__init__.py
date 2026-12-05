"""DTOs de consulta de la capa de aplicación."""

from fincas_backend.application.dto.queries.finca_queries import (
    GetFincaByIdQuery,
    ListFincasQuery,
)
from fincas_backend.application.dto.queries.user_queries import (
    GetUserByIdQuery,
    ListUsersQuery,
)

__all__ = [
    "GetFincaByIdQuery",
    "GetUserByIdQuery",
    "ListFincasQuery",
    "ListUsersQuery",
]
