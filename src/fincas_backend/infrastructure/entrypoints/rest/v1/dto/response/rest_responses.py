"""Esquemas Pydantic v2 de respuesta HTTP para la API REST v1."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ApiErrorResponse(BaseModel):
    """Estructura uniforme de error devuelta por la API REST."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": 404,
                "message": "No se encontró ninguna finca con el identificador 'finca-001'.",
            }
        }
    )

    status: int = Field(..., description="Código de estado HTTP correspondiente al error.")
    message: str = Field(..., description="Mensaje descriptivo del error.")


class UserRestResponse(BaseModel):
    """Representación HTTP pública de un usuario sin exponer credenciales."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "name": "Camila Mendoza",
                "email": "camila.mendoza@agrocolombia.example",
                "role": "MEMBER",
                "status": "ACTIVE",
                "created_at": "2026-01-15T14:30:00Z",
                "updated_at": "2026-01-15T14:30:00Z",
            }
        },
    )

    id: str = Field(..., description="Identificador único UUID del usuario.")
    name: str = Field(..., description="Nombre completo del usuario.")
    email: str = Field(..., description="Correo electrónico del usuario.")
    role: str = Field(..., description="Rol asignado al usuario.")
    status: str = Field(..., description="Estado actual de la cuenta del usuario.")
    created_at: datetime | None = Field(
        default=None,
        description="Fecha y hora de creación del registro en UTC.",
    )
    updated_at: datetime | None = Field(
        default=None,
        description="Fecha y hora de última actualización en UTC.",
    )


class AuthTokenRestResponse(BaseModel):
    """Respuesta HTTP de autenticación con token JWT y perfil del usuario."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "access_token": "<token-jwt>",
                "token_type": "Bearer",
                "expires_in": 3600,
                "user": {
                    "id": "550e8400-e29b-41d4-a716-446655440000",
                    "name": "Camila Mendoza",
                    "email": "camila.mendoza@agrocolombia.example",
                    "role": "MEMBER",
                    "status": "ACTIVE",
                    "created_at": "2026-01-15T14:30:00Z",
                    "updated_at": "2026-01-15T14:30:00Z",
                },
            }
        },
    )

    access_token: str = Field(
        ...,
        repr=False,
        description="Token JWT de acceso emitido para la sesión.",
    )
    token_type: str = Field(..., description="Esquema del token de autorización (Bearer).")
    expires_in: int = Field(..., description="Tiempo de vigencia del token en segundos.")
    user: UserRestResponse = Field(..., description="Información pública del usuario autenticado.")


class FincaRestResponse(BaseModel):
    """Representación HTTP de salida de una finca registrada."""

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440001",
                "nombre": "Finca El Cafetal",
                "num_hectareas": "24.50",
                "metros_cuadrados": "245000.00",
                "propietario": "Mateo Valencia",
                "capataz": "Jorge Salazar",
                "pais": "Colombia",
                "departamento": "Antioquia",
                "ciudad": "Jardín",
                "produce_leche": True,
                "produce_cereales": False,
                "produce_frutas": True,
                "produce_verduras": False,
                "created_at": "2026-01-15T14:30:00Z",
                "updated_at": "2026-01-15T14:30:00Z",
            }
        },
    )

    id: str = Field(..., description="Identificador único de la finca.")
    nombre: str = Field(..., description="Nombre identificativo de la finca.")
    num_hectareas: Decimal = Field(..., description="Extensión de la finca en hectáreas.")
    metros_cuadrados: Decimal = Field(
        ...,
        description="Superficie equivalente de la finca en metros cuadrados.",
    )
    propietario: str = Field(..., description="Nombre completo del propietario de la finca.")
    capataz: str = Field(..., description="Nombre completo del capataz responsable de la finca.")
    pais: str = Field(..., description="País donde se ubica la finca.")
    departamento: str = Field(..., description="Departamento donde se ubica la finca.")
    ciudad: str = Field(..., description="Ciudad o municipio donde se ubica la finca.")
    produce_leche: bool = Field(..., description="Indica si la finca tiene producción lechera.")
    produce_cereales: bool = Field(..., description="Indica si la finca produce cereales.")
    produce_frutas: bool = Field(..., description="Indica si la finca produce frutas.")
    produce_verduras: bool = Field(..., description="Indica si la finca produce verduras.")
    created_at: datetime | None = Field(
        default=None,
        description="Fecha y hora de creación del registro en UTC.",
    )
    updated_at: datetime | None = Field(
        default=None,
        description="Fecha y hora de última actualización en UTC.",
    )
