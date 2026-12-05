"""DTOs de solicitud de la capa de aplicación."""

from fincas_backend.application.dto.request.finca_requests import (
    CreateFincaRequest,
    UpdateFincaRequest,
)
from fincas_backend.application.dto.request.user_requests import (
    CreateUserRequest,
    LoginRequest,
    RegisterUserRequest,
    UpdateUserRequest,
)

__all__ = [
    "CreateFincaRequest",
    "CreateUserRequest",
    "LoginRequest",
    "RegisterUserRequest",
    "UpdateFincaRequest",
    "UpdateUserRequest",
]
