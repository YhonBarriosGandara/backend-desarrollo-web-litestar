"""Mapeador entre DTOs de aplicación y el modelo de dominio de usuarios."""

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.request import (
    CreateUserRequest,
    LoginRequest,
    RegisterUserRequest,
    UpdateUserRequest,
)
from fincas_backend.application.dto.response import AuthTokenResponse, UserResponse
from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.ports.outbound import IssuedToken, PasswordHasherPort
from fincas_backend.domain.value_objects import PlainPassword, UserEmail, UserId, UserName


class UserApplicationMapper:
    """Convierte solicitudes, comandos, modelos de dominio y respuestas de usuario."""

    @staticmethod
    def to_register_command(request: RegisterUserRequest) -> RegisterUserCommand:
        """Convertir una solicitud de registro en su comando de aplicación."""
        return RegisterUserCommand(
            name=request.name, email=request.email, password=request.password
        )

    @staticmethod
    def to_create_command(
        request: CreateUserRequest, *, user_id: str | None = None
    ) -> CreateUserCommand:
        """Convertir una solicitud de creación en su comando de aplicación."""
        return CreateUserCommand(
            name=request.name,
            email=request.email,
            password=request.password,
            role=request.role,
            status=request.status,
            user_id=user_id,
        )

    @staticmethod
    def to_update_command(user_id: str, request: UpdateUserRequest) -> UpdateUserCommand:
        """Convertir una solicitud de actualización en su comando de aplicación."""
        return UpdateUserCommand(
            user_id=user_id,
            name=request.name,
            email=request.email,
            role=request.role,
            status=request.status,
            password=request.password,
        )

    @staticmethod
    def to_login_command(request: LoginRequest) -> LoginCommand:
        """Convertir una solicitud de inicio de sesión en su comando de autenticación."""
        return LoginCommand(email=request.email, password=request.password)

    @staticmethod
    def from_register_command_to_model(
        command: RegisterUserCommand, hasher: PasswordHasherPort
    ) -> UserModel:
        """Construir un usuario activo con rol MEMBER a partir del comando de registro."""
        return UserModel.create(
            name=UserName(command.name),
            email=UserEmail(command.email),
            password=hasher.hash(PlainPassword(command.password)),
            role=UserRole.MEMBER,
            status=UserStatus.ACTIVE,
        )

    @staticmethod
    def from_create_command_to_model(
        command: CreateUserCommand, hasher: PasswordHasherPort
    ) -> UserModel:
        """Construir un modelo de usuario validando todos sus objetos de valor."""
        user_id = UserId(command.user_id) if command.user_id is not None else None
        return UserModel.create(
            user_id=user_id,
            name=UserName(command.name),
            email=UserEmail(command.email),
            password=hasher.hash(PlainPassword(command.password)),
            role=UserRole.from_str(command.role),
            status=UserStatus.from_str(command.status),
        )

    @staticmethod
    def from_update_command_to_model(
        command: UpdateUserCommand, existing: UserModel, hasher: PasswordHasherPort
    ) -> UserModel:
        """Actualizar un usuario conservando el hash si no se suministra contraseña."""
        new_password = (
            hasher.hash(PlainPassword(command.password))
            if command.password is not None and command.password.strip()
            else None
        )
        return existing.update_profile(
            name=UserName(command.name),
            email=UserEmail(command.email),
            role=UserRole.from_str(command.role),
            status=UserStatus.from_str(command.status),
            password=new_password,
        )

    @staticmethod
    def to_response(model: UserModel) -> UserResponse:
        """Transformar un modelo de usuario en un DTO de respuesta seguro."""
        return UserResponse(
            id=model.id.value,
            name=model.name.value,
            email=model.email.value,
            role=model.role.value,
            status=model.status.value,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_auth_response(token: IssuedToken, model: UserModel) -> AuthTokenResponse:
        """Combinar un token emitido y un modelo de usuario en la respuesta de sesión."""
        return AuthTokenResponse(
            access_token=token.access_token,
            token_type=token.token_type,
            expires_in=token.expires_in,
            user=UserApplicationMapper.to_response(model),
        )
