"""Contratos de casos de uso (puertos de entrada) para usuarios y autenticación."""

from typing import Protocol, runtime_checkable

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    DeleteUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.queries import GetUserByIdQuery, ListUsersQuery
from fincas_backend.application.dto.response import AuthTokenResponse, UserResponse


@runtime_checkable
class LoginUseCase(Protocol):
    """Caso de uso para autenticar credenciales y emitir un token de acceso."""

    async def execute(self, command: LoginCommand) -> AuthTokenResponse: ...


@runtime_checkable
class RegisterUserUseCase(Protocol):
    """Caso de uso para el registro público de un nuevo usuario."""

    async def execute(self, command: RegisterUserCommand) -> UserResponse: ...


@runtime_checkable
class CreateUserUseCase(Protocol):
    """Caso de uso para crear un usuario desde administración."""

    async def execute(self, command: CreateUserCommand) -> UserResponse: ...


@runtime_checkable
class GetUserByIdUseCase(Protocol):
    """Caso de uso para consultar un usuario por su identificador."""

    async def execute(self, query: GetUserByIdQuery) -> UserResponse: ...


@runtime_checkable
class ListUsersUseCase(Protocol):
    """Caso de uso para listar todos los usuarios registrados."""

    async def execute(self, query: ListUsersQuery) -> list[UserResponse]: ...


@runtime_checkable
class UpdateUserUseCase(Protocol):
    """Caso de uso para actualizar los datos de un usuario existente."""

    async def execute(self, command: UpdateUserCommand) -> UserResponse: ...


@runtime_checkable
class DeleteUserUseCase(Protocol):
    """Caso de uso para eliminar un usuario por su identificador."""

    async def execute(self, command: DeleteUserCommand) -> None: ...
