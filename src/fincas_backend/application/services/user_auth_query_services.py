"""Servicios de aplicación para autenticación y consultas de usuarios."""

from fincas_backend.application.dto.command import LoginCommand
from fincas_backend.application.dto.queries import GetUserByIdQuery, ListUsersQuery
from fincas_backend.application.dto.response import AuthTokenResponse, UserResponse
from fincas_backend.application.mappers import UserApplicationMapper
from fincas_backend.domain.exceptions import InvalidCredentialsException, UserNotFoundException
from fincas_backend.domain.ports.outbound import (
    PasswordHasherPort,
    TokenProviderPort,
    UserRepositoryPort,
)
from fincas_backend.domain.value_objects import PlainPassword, UserEmail, UserId


class LoginService:
    """Autentica a un usuario activo y emite su token de acceso."""

    def __init__(
        self,
        user_repository: UserRepositoryPort,
        password_hasher: PasswordHasherPort,
        token_provider: TokenProviderPort,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher
        self._token_provider = token_provider

    async def execute(self, command: LoginCommand) -> AuthTokenResponse:
        """Validar credenciales, comprobar estado activo y emitir token de sesión."""
        email = UserEmail(command.email)
        plain_password = PlainPassword(command.password)

        user = await self._user_repository.get_by_email(email)
        if user is None or not self._password_hasher.verify(plain_password, user.password):
            raise InvalidCredentialsException.because_invalid_credentials()

        if not user.is_active():
            raise InvalidCredentialsException.because_user_not_active()

        token = self._token_provider.create_access_token(user)
        return UserApplicationMapper.to_auth_response(token, user)


class GetUserByIdService:
    """Consulta un usuario existente mediante su identificador único."""

    def __init__(self, user_repository: UserRepositoryPort) -> None:
        self._user_repository = user_repository

    async def execute(self, query: GetUserByIdQuery) -> UserResponse:
        """Obtener y mapear el usuario solicitado o lanzar error si no existe."""
        user_id = UserId(query.user_id)
        user = await self._user_repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundException.because_id_not_found(user_id.value)

        return UserApplicationMapper.to_response(user)


class ListUsersService:
    """Obtiene el listado completo de usuarios registrados."""

    def __init__(self, user_repository: UserRepositoryPort) -> None:
        self._user_repository = user_repository

    async def execute(self, query: ListUsersQuery) -> list[UserResponse]:
        """Recuperar todos los usuarios del repositorio y transformarlos a DTOs."""
        users = await self._user_repository.list_all()
        return [UserApplicationMapper.to_response(user) for user in users]
