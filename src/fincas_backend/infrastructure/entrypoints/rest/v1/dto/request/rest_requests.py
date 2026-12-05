"""Esquemas Pydantic v2 de solicitud HTTP para la API REST v1."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class RegisterRestRequest(BaseModel):
    """Carga útil HTTP para el registro público de un usuario."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "name": "Camila Mendoza",
                "email": "camila.mendoza@agrocolombia.example",
                "password": "********",
            }
        },
    )

    name: str = Field(..., description="Nombre completo del usuario a registrar.")
    email: str = Field(..., description="Correo electrónico único del usuario.")
    password: str = Field(..., repr=False, description="Contraseña de acceso en texto plano.")


class LoginRestRequest(BaseModel):
    """Carga útil HTTP para el inicio de sesión con credenciales."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "email": "camila.mendoza@agrocolombia.example",
                "password": "********",
            }
        },
    )

    email: str = Field(..., description="Correo electrónico registrado del usuario.")
    password: str = Field(..., repr=False, description="Contraseña de acceso del usuario.")


class CreateUserRestRequest(BaseModel):
    """Carga útil HTTP para crear un usuario desde administración."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "name": "Carlos Restrepo",
                "email": "carlos.restrepo@agrocolombia.example",
                "password": "********",
                "role": "REVIEWER",
                "status": "ACTIVE",
            }
        },
    )

    name: str = Field(..., description="Nombre completo del usuario.")
    email: str = Field(..., description="Correo electrónico único del usuario.")
    password: str = Field(..., repr=False, description="Contraseña inicial del usuario.")
    role: str = Field(..., description="Rol asignado al usuario (ADMIN, REVIEWER o MEMBER).")
    status: str = Field(
        default="PENDING",
        description="Estado inicial de la cuenta (PENDING, ACTIVE, INACTIVE o BLOCKED).",
    )


class UpdateUserRestRequest(BaseModel):
    """Carga útil HTTP para actualizar los datos de un usuario."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "name": "Carlos Restrepo",
                "email": "carlos.restrepo@agrocolombia.example",
                "role": "ADMIN",
                "status": "ACTIVE",
                "password": None,
            }
        },
    )

    name: str = Field(..., description="Nombre completo actualizado del usuario.")
    email: str = Field(..., description="Correo electrónico actualizado del usuario.")
    role: str = Field(..., description="Rol actualizado del usuario (ADMIN, REVIEWER o MEMBER).")
    status: str = Field(
        ...,
        description="Estado actualizado de la cuenta (PENDING, ACTIVE, INACTIVE o BLOCKED).",
    )
    password: str | None = Field(
        default=None,
        repr=False,
        description="Nueva contraseña opcional en texto plano; si se omite se conserva la actual.",
    )


class _BaseFincaRestRequest(BaseModel):
    """Campos comunes para la creación y actualización HTTP de una finca."""

    model_config = ConfigDict(str_strip_whitespace=False)

    nombre: str = Field(..., description="Nombre identificativo de la finca.")
    num_hectareas: Decimal = Field(
        ...,
        description="Extensión total de la finca expresada en hectáreas.",
    )
    propietario: str = Field(..., description="Nombre completo del propietario de la finca.")
    capataz: str = Field(..., description="Nombre completo del capataz responsable de la finca.")
    departamento: str = Field(..., description="Departamento donde se ubica la finca.")
    ciudad: str = Field(..., description="Ciudad o municipio donde se ubica la finca.")
    pais: str | None = Field(
        default=None,
        description="País de ubicación de la finca; si se omite se asigna el valor por defecto.",
    )
    produce_leche: bool = Field(
        default=False,
        description="Indica si la finca tiene producción lechera.",
    )
    produce_cereales: bool = Field(
        default=False,
        description="Indica si la finca produce cereales.",
    )
    produce_frutas: bool = Field(
        default=False,
        description="Indica si la finca produce frutas.",
    )
    produce_verduras: bool = Field(
        default=False,
        description="Indica si la finca produce verduras.",
    )


class CreateFincaRestRequest(_BaseFincaRestRequest):
    """Carga útil HTTP para registrar una nueva finca."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "nombre": "Finca El Cafetal",
                "num_hectareas": "24.50",
                "propietario": "Mateo Valencia",
                "capataz": "Jorge Salazar",
                "departamento": "Antioquia",
                "ciudad": "Jardín",
                "pais": "Colombia",
                "produce_leche": True,
                "produce_cereales": False,
                "produce_frutas": True,
                "produce_verduras": False,
                "id": None,
            }
        },
    )

    id: str | None = Field(
        default=None,
        description="Identificador externo opcional de la finca; si se omite se genera un UUID.",
    )


class UpdateFincaRestRequest(_BaseFincaRestRequest):
    """Carga útil HTTP para actualizar los datos de una finca existente."""

    model_config = ConfigDict(
        str_strip_whitespace=False,
        json_schema_extra={
            "example": {
                "nombre": "Finca El Cafetal Norte",
                "num_hectareas": "30.00",
                "propietario": "Mateo Valencia",
                "capataz": "Jorge Salazar",
                "departamento": "Antioquia",
                "ciudad": "Jardín",
                "pais": "Colombia",
                "produce_leche": True,
                "produce_cereales": True,
                "produce_frutas": True,
                "produce_verduras": False,
            }
        },
    )
