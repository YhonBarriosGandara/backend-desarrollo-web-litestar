"""DTOs Pydantic de solicitud para la API REST v1."""

from fincas_backend.infrastructure.entrypoints.rest.v1.dto.request.rest_requests import (
    CreateFincaRestRequest,
    CreateUserRestRequest,
    LoginRestRequest,
    RegisterRestRequest,
    UpdateFincaRestRequest,
    UpdateUserRestRequest,
)

__all__ = [
    "CreateFincaRestRequest",
    "CreateUserRestRequest",
    "LoginRestRequest",
    "RegisterRestRequest",
    "UpdateFincaRestRequest",
    "UpdateUserRestRequest",
]
