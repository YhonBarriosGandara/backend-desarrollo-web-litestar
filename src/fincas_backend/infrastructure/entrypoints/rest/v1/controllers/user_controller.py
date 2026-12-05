"""Controlador REST v1 para la gestión y consulta de usuarios protegida por RBAC."""

from litestar import Controller, delete, get, post, put
from litestar.datastructures import State
from litestar.params import FromPath, JSONBody
from litestar.status_codes import HTTP_201_CREATED, HTTP_204_NO_CONTENT

from fincas_backend.application.dto.command import DeleteUserCommand
from fincas_backend.application.dto.queries import GetUserByIdQuery, ListUsersQuery
from fincas_backend.infrastructure.config.container import AppContainer
from fincas_backend.infrastructure.entrypoints.rest.v1.dto import (
    CreateUserRestRequest,
    UpdateUserRestRequest,
    UserRestResponse,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.mappers import AuthUserRestMapper
from fincas_backend.infrastructure.security import require_admin, require_admin_or_reviewer


class UserController(Controller):
    """Expone las operaciones CRUDL sobre usuarios con control de acceso por rol."""

    path = "/api/v1/users"
    tags = ["Usuarios"]
    security = [{"BearerAuth": []}]

    @post(
        "/",
        status_code=HTTP_201_CREATED,
        guards=[require_admin],
        summary="Crear usuario (ADMIN)",
    )
    async def create_user(
        self,
        data: JSONBody[CreateUserRestRequest],
        state: State,
    ) -> UserRestResponse:
        """Crear un usuario desde administración con rol y estado explícitos."""
        container: AppContainer = state.container
        command = AuthUserRestMapper.to_create_command(data)
        user = await container.create_user_use_case.execute(command)
        return AuthUserRestMapper.to_user_response(user)

    @get(
        "/",
        guards=[require_admin_or_reviewer],
        summary="Listar usuarios (ADMIN o REVIEWER)",
    )
    async def list_users(self, state: State) -> list[UserRestResponse]:
        """Listar todos los usuarios registrados sin exponer credenciales."""
        container: AppContainer = state.container
        users = await container.list_users_use_case.execute(ListUsersQuery())
        return [AuthUserRestMapper.to_user_response(user) for user in users]

    @get(
        "/{user_id:str}",
        guards=[require_admin_or_reviewer],
        summary="Consultar usuario por ID",
    )
    async def get_user_by_id(
        self,
        user_id: FromPath[str],
        state: State,
    ) -> UserRestResponse:
        """Obtener el detalle público de un usuario mediante su identificador."""
        container: AppContainer = state.container
        user = await container.get_user_by_id_use_case.execute(GetUserByIdQuery(user_id=user_id))
        return AuthUserRestMapper.to_user_response(user)

    @put(
        "/{user_id:str}",
        guards=[require_admin],
        summary="Actualizar usuario (ADMIN)",
    )
    async def update_user(
        self,
        user_id: FromPath[str],
        data: JSONBody[UpdateUserRestRequest],
        state: State,
    ) -> UserRestResponse:
        """Actualizar los datos de un usuario existente manteniendo la contraseña si se omite."""
        container: AppContainer = state.container
        command = AuthUserRestMapper.to_update_command(user_id, data)
        user = await container.update_user_use_case.execute(command)
        return AuthUserRestMapper.to_user_response(user)

    @delete(
        "/{user_id:str}",
        status_code=HTTP_204_NO_CONTENT,
        guards=[require_admin],
        summary="Eliminar usuario (ADMIN)",
    )
    async def delete_user(self, user_id: FromPath[str], state: State) -> None:
        """Eliminar un usuario existente mediante su identificador único."""
        container: AppContainer = state.container
        await container.delete_user_use_case.execute(DeleteUserCommand(user_id=user_id))
