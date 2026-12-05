"""Servicios de aplicación para la gestión CRUDL de fincas."""

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    DeleteFincaCommand,
    UpdateFincaCommand,
)
from fincas_backend.application.dto.queries import GetFincaByIdQuery, ListFincasQuery
from fincas_backend.application.dto.response import FincaResponse
from fincas_backend.application.mappers import FincaApplicationMapper
from fincas_backend.domain.exceptions import FincaAlreadyExistsException, FincaNotFoundException
from fincas_backend.domain.models import FincaModel
from fincas_backend.domain.ports.outbound import FincaRepositoryPort
from fincas_backend.domain.value_objects import FincaId


async def _get_existing_finca_or_raise(
    finca_repository: FincaRepositoryPort,
    raw_id: str,
) -> FincaModel:
    """Validar el identificador y recuperar la finca o lanzar error si no existe."""
    finca_id = FincaId(raw_id)
    finca = await finca_repository.get_by_id(finca_id)
    if finca is None:
        raise FincaNotFoundException.because_id_not_found(finca_id.value)

    return finca


class _FincaServiceBase:
    """Base común con la dependencia del repositorio de fincas."""

    def __init__(self, finca_repository: FincaRepositoryPort) -> None:
        self._finca_repository = finca_repository


class CreateFincaService(_FincaServiceBase):
    """Registra una nueva finca verificando que su identificador no esté duplicado."""

    async def execute(self, command: CreateFincaCommand) -> FincaResponse:
        """Construir la finca, validar unicidad de identificador y persistirla."""
        model = FincaApplicationMapper.from_create_command_to_model(command)
        if await self._finca_repository.get_by_id(model.id) is not None:
            raise FincaAlreadyExistsException.because_id_exists(model.id.value)

        saved = await self._finca_repository.save(model)
        return FincaApplicationMapper.to_response(saved)


class GetFincaByIdService(_FincaServiceBase):
    """Consulta una finca existente mediante su identificador único."""

    async def execute(self, query: GetFincaByIdQuery) -> FincaResponse:
        """Obtener y mapear la finca solicitada o lanzar error si no existe."""
        finca = await _get_existing_finca_or_raise(self._finca_repository, query.finca_id)
        return FincaApplicationMapper.to_response(finca)


class ListFincasService(_FincaServiceBase):
    """Obtiene el listado completo de fincas registradas."""

    async def execute(self, query: ListFincasQuery) -> list[FincaResponse]:
        """Recuperar todas las fincas del repositorio y transformarlas a DTOs."""
        fincas = await self._finca_repository.list_all()
        return [FincaApplicationMapper.to_response(finca) for finca in fincas]


class UpdateFincaService(_FincaServiceBase):
    """Actualiza los datos de una finca existente preservando su identidad."""

    async def execute(self, command: UpdateFincaCommand) -> FincaResponse:
        """Comprobar existencia, aplicar cambios al modelo y persistir la actualización."""
        existing = await _get_existing_finca_or_raise(self._finca_repository, command.finca_id)
        updated = FincaApplicationMapper.from_update_command_to_model(command, existing)
        saved = await self._finca_repository.update(updated)
        return FincaApplicationMapper.to_response(saved)


class DeleteFincaService(_FincaServiceBase):
    """Elimina una finca existente por su identificador único."""

    async def execute(self, command: DeleteFincaCommand) -> None:
        """Comprobar que la finca exista y eliminarla del repositorio."""
        existing = await _get_existing_finca_or_raise(self._finca_repository, command.finca_id)
        await self._finca_repository.delete(existing.id)
