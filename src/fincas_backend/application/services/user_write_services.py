"""Servicios de aplicación para registro, creación, actualización y eliminación de usuarios."""

from fincas_backend.application.dto.command import (
    CreateUserCommand,
    DeleteUserCommand,
    RegisterUserCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.response import UserResponse
from fincas_backend.application.mappers import UserApplicationMapper
from fincas_backend.domain.exceptions import UserAlreadyExistsException, UserNotFoundException
from fincas_backend.domain.ports.outbound import PasswordHasherPort, UserRepositoryPort
from fincas_backend.domain.value_objects import UserEmail, UserId


async def _ensure_email_available(
    user_repository: UserRepositoryPort,
    email: UserEmail,
    *,
    ignore_user_id: UserId | None = None,
) -> None:
    """Verificar que el correo electrónico no pertenezca a otro usuario registrado."""
    existing = await user_repository.get_by_email(email)
    if existing is not None and existing.id != ignore_user_id:
        raise UserAlreadyExistsException.because_email_exists(email.value)


class RegisterUserService:
    """Registra públicamente una nueva cuenta de usuario activa."""

    def __init__(
        self,
        user_repository: UserRepositoryPort,
        password_hasher: PasswordHasherPort,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher

    async def execute(self, command: RegisterUserCommand) -> UserResponse:
        """Validar disponibilidad del correo, registrar usuario MEMBER activo y persistirlo."""
        email = UserEmail(command.email)
        await _ensure_email_available(self._user_repository, email)
        user = UserApplicationMapper.from_register_command_to_model(command, self._password_hasher)
        saved = await self._user_repository.save(user)
        return UserApplicationMapper.to_response(saved)


class CreateUserService:
    """Crea un usuario desde administración con rol y estado configurables."""

    def __init__(
        self,
        user_repository: UserRepositoryPort,
        password_hasher: PasswordHasherPort,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher

    async def execute(self, command: CreateUserCommand) -> UserResponse:
        """Validar disponibilidad del correo, crear usuario administrativo y persistirlo."""
        email = UserEmail(command.email)
        await _ensure_email_available(self._user_repository, email)
        user = UserApplicationMapper.from_create_command_to_model(command, self._password_hasher)
        saved = await self._user_repository.save(user)
        return UserApplicationMapper.to_response(saved)


class UpdateUserService:
    """Actualiza el perfil, rol, estado y contraseña opcional de un usuario existente."""

    def __init__(
        self,
        user_repository: UserRepositoryPort,
        password_hasher: PasswordHasherPort,
    ) -> None:
        self._user_repository = user_repository
        self._password_hasher = password_hasher

    async def execute(self, command: UpdateUserCommand) -> UserResponse:
        """Validar existencia y unicidad de correo antes de actualizar el usuario."""
        user_id = UserId(command.user_id)
        existing = await self._user_repository.get_by_id(user_id)
        if existing is None:
            raise UserNotFoundException.because_id_not_found(user_id.value)

        target_email = UserEmail(command.email)
        await _ensure_email_available(
            self._user_repository,
            target_email,
            ignore_user_id=existing.id,
        )
        updated = UserApplicationMapper.from_update_command_to_model(
            command,
            existing,
            self._password_hasher,
        )
        saved = await self._user_repository.update(updated)
        return UserApplicationMapper.to_response(saved)


class DeleteUserService:
    """Elimina un usuario existente por su identificador único."""

    def __init__(self, user_repository: UserRepositoryPort) -> None:
        self._user_repository = user_repository

    async def execute(self, command: DeleteUserCommand) -> None:
        """Comprobar que el usuario exista y eliminarlo del repositorio."""
        user_id = UserId(command.user_id)
        existing = await self._user_repository.get_by_id(user_id)
        if existing is None:
            raise UserNotFoundException.because_id_not_found(user_id.value)

        await self._user_repository.delete(user_id)
