"""Esquemas Pydantic de solicitud y respuesta para la API REST v1."""

from fincas_backend.infrastructure.entrypoints.rest.v1.dto.request import (
    CreateFincaRestRequest,
    CreateUserRestRequest,
    LoginRestRequest,
    RegisterRestRequest,
    UpdateFincaRestRequest,
    UpdateUserRestRequest,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.dto.response import (
    ApiErrorResponse,
    AuthTokenRestResponse,
    FincaRestResponse,
    UserRestResponse,
)

__all__ = [
    "ApiErrorResponse",
    "AuthTokenRestResponse",
    "CreateFincaRestRequest",
    "CreateUserRestRequest",
    "FincaRestResponse",
    "LoginRestRequest",
    "RegisterRestRequest",
    "UpdateFincaRestRequest",
    "UpdateUserRestRequest",
    "UserRestResponse",
]
