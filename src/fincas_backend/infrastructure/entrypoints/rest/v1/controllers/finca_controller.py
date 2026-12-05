"""Controlador REST v1 para la gestión CRUDL de fincas protegida por RBAC."""

from litestar import Controller, delete, get, post, put
from litestar.datastructures import State
from litestar.params import FromPath, JSONBody
from litestar.status_codes import HTTP_201_CREATED, HTTP_204_NO_CONTENT

from fincas_backend.application.dto.command import DeleteFincaCommand
from fincas_backend.application.dto.queries import GetFincaByIdQuery, ListFincasQuery
from fincas_backend.infrastructure.config.container import AppContainer
from fincas_backend.infrastructure.entrypoints.rest.v1.dto import (
    CreateFincaRestRequest,
    FincaRestResponse,
    UpdateFincaRestRequest,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.mappers import FincaRestMapper
from fincas_backend.infrastructure.security import (
    require_admin,
    require_admin_or_member,
    require_authenticated,
)


class FincaController(Controller):
    """Expone las operaciones CRUDL sobre fincas con control de acceso por rol."""

    path = "/api/v1/fincas"
    tags = ["Fincas"]
    security = [{"BearerAuth": []}]

    @post(
        "/",
        status_code=HTTP_201_CREATED,
        guards=[require_admin_or_member],
        summary="Crear finca (ADMIN o MEMBER)",
    )
    async def create_finca(
        self,
        data: JSONBody[CreateFincaRestRequest],
        state: State,
    ) -> FincaRestResponse:
        """Registrar una nueva finca calculando metros cuadrados y país por defecto."""
        container: AppContainer = state.container
        command = FincaRestMapper.to_create_command(data)
        finca = await container.create_finca_use_case.execute(command)
        return FincaRestMapper.to_finca_response(finca)

    @get(
        "/",
        guards=[require_authenticated],
        summary="Listar fincas",
    )
    async def list_fincas(self, state: State) -> list[FincaRestResponse]:
        """Listar todas las fincas registradas para cualquier usuario autenticado."""
        container: AppContainer = state.container
        fincas = await container.list_fincas_use_case.execute(ListFincasQuery())
        return [FincaRestMapper.to_finca_response(finca) for finca in fincas]

    @get(
        "/{finca_id:str}",
        guards=[require_authenticated],
        summary="Consultar finca por ID",
    )
    async def get_finca_by_id(
        self,
        finca_id: FromPath[str],
        state: State,
    ) -> FincaRestResponse:
        """Obtener el detalle completo de una finca mediante su identificador."""
        container: AppContainer = state.container
        finca = await container.get_finca_by_id_use_case.execute(
            GetFincaByIdQuery(finca_id=finca_id)
        )
        return FincaRestMapper.to_finca_response(finca)

    @put(
        "/{finca_id:str}",
        guards=[require_admin_or_member],
        summary="Actualizar finca (ADMIN o MEMBER)",
    )
    async def update_finca(
        self,
        finca_id: FromPath[str],
        data: JSONBody[UpdateFincaRestRequest],
        state: State,
    ) -> FincaRestResponse:
        """Actualizar los atributos de una finca existente preservando su identidad."""
        container: AppContainer = state.container
        command = FincaRestMapper.to_update_command(finca_id, data)
        finca = await container.update_finca_use_case.execute(command)
        return FincaRestMapper.to_finca_response(finca)

    @delete(
        "/{finca_id:str}",
        status_code=HTTP_204_NO_CONTENT,
        guards=[require_admin],
        summary="Eliminar finca (ADMIN)",
    )
    async def delete_finca(self, finca_id: FromPath[str], state: State) -> None:
        """Eliminar una finca existente mediante su identificador único."""
        container: AppContainer = state.container
        await container.delete_finca_use_case.execute(DeleteFincaCommand(finca_id=finca_id))
