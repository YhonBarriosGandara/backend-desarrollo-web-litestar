"""DTOs de respuesta de aplicación para usuarios y autenticación."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True, slots=True)
class UserResponse:
    """Representación de salida de un usuario sin exponer credenciales."""

    id: str
    name: str
    email: str
    role: str
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class AuthTokenResponse:
    """Respuesta de autenticación con el token emitido y el perfil del usuario."""

    access_token: str = field(repr=False)
    token_type: str
    expires_in: int
    user: UserResponse
