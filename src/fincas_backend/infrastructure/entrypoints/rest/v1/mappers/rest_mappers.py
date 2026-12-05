"""Mapeadores entre esquemas REST Pydantic v2 y DTOs de la capa de aplicación."""

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    CreateUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateFincaCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.response import (
    AuthTokenResponse,
    FincaResponse,
    UserResponse,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.dto.request import (
    CreateFincaRestRequest,
    CreateUserRestRequest,
    LoginRestRequest,
    RegisterRestRequest,
    UpdateFincaRestRequest,
    UpdateUserRestRequest,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.dto.response import (
    AuthTokenRestResponse,
    FincaRestResponse,
    UserRestResponse,
)


class AuthUserRestMapper:
    """Convierte DTOs REST de autenticación y usuarios hacia y desde la capa de aplicación."""

    @staticmethod
    def to_register_command(request: RegisterRestRequest) -> RegisterUserCommand:
        """Convertir una solicitud HTTP de registro en el comando de aplicación."""
        return RegisterUserCommand(
            name=request.name,
            email=request.email,
            password=request.password,
        )

    @staticmethod
    def to_login_command(request: LoginRestRequest) -> LoginCommand:
        """Convertir una solicitud HTTP de inicio de sesión en el comando de aplicación."""
        return LoginCommand(
            email=request.email,
            password=request.password,
        )

    @staticmethod
    def to_create_command(request: CreateUserRestRequest) -> CreateUserCommand:
        """Convertir una solicitud HTTP administrativa de creación en el comando de aplicación."""
        return CreateUserCommand(
            name=request.name,
            email=request.email,
            password=request.password,
            role=request.role,
            status=request.status,
        )

    @staticmethod
    def to_update_command(user_id: str, request: UpdateUserRestRequest) -> UpdateUserCommand:
        """Convertir una solicitud HTTP de actualización en el comando de aplicación."""
        return UpdateUserCommand(
            user_id=user_id,
            name=request.name,
            email=request.email,
            role=request.role,
            status=request.status,
            password=request.password,
        )

    @staticmethod
    def to_user_response(response: UserResponse) -> UserRestResponse:
        """Convertir una respuesta de aplicación de usuario en su DTO HTTP público."""
        return UserRestResponse(
            id=response.id,
            name=response.name,
            email=response.email,
            role=response.role,
            status=response.status,
            created_at=response.created_at,
            updated_at=response.updated_at,
        )

    @staticmethod
    def to_auth_response(response: AuthTokenResponse) -> AuthTokenRestResponse:
        """Convertir una respuesta de autenticación de aplicación en su DTO HTTP."""
        return AuthTokenRestResponse(
            access_token=response.access_token,
            token_type=response.token_type,
            expires_in=response.expires_in,
            user=AuthUserRestMapper.to_user_response(response.user),
        )


class FincaRestMapper:
    """Convierte DTOs REST de fincas hacia y desde la capa de aplicación."""

    @staticmethod
    def to_create_command(request: CreateFincaRestRequest) -> CreateFincaCommand:
        """Convertir una solicitud HTTP de creación de finca en el comando de aplicación."""
        return CreateFincaCommand(
            nombre=request.nombre,
            num_hectareas=request.num_hectareas,
            propietario=request.propietario,
            capataz=request.capataz,
            departamento=request.departamento,
            ciudad=request.ciudad,
            pais=request.pais,
            produce_leche=request.produce_leche,
            produce_cereales=request.produce_cereales,
            produce_frutas=request.produce_frutas,
            produce_verduras=request.produce_verduras,
            finca_id=request.id,
        )

    @staticmethod
    def to_update_command(finca_id: str, request: UpdateFincaRestRequest) -> UpdateFincaCommand:
        """Convertir una solicitud HTTP de actualización de finca en el comando de aplicación."""
        return UpdateFincaCommand(
            finca_id=finca_id,
            nombre=request.nombre,
            num_hectareas=request.num_hectareas,
            propietario=request.propietario,
            capataz=request.capataz,
            departamento=request.departamento,
            ciudad=request.ciudad,
            pais=request.pais,
            produce_leche=request.produce_leche,
            produce_cereales=request.produce_cereales,
            produce_frutas=request.produce_frutas,
            produce_verduras=request.produce_verduras,
        )

    @staticmethod
    def to_finca_response(response: FincaResponse) -> FincaRestResponse:
        """Convertir una respuesta de aplicación de finca en su DTO HTTP."""
        return FincaRestResponse(
            id=response.id,
            nombre=response.nombre,
            num_hectareas=response.num_hectareas,
            metros_cuadrados=response.metros_cuadrados,
            propietario=response.propietario,
            capataz=response.capataz,
            pais=response.pais,
            departamento=response.departamento,
            ciudad=response.ciudad,
            produce_leche=response.produce_leche,
            produce_cereales=response.produce_cereales,
            produce_frutas=response.produce_frutas,
            produce_verduras=response.produce_verduras,
            created_at=response.created_at,
            updated_at=response.updated_at,
        )
