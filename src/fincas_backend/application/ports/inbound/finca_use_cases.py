"""Contratos de casos de uso (puertos de entrada) para la gestión de fincas."""

from typing import Protocol, runtime_checkable

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    DeleteFincaCommand,
    UpdateFincaCommand,
)
from fincas_backend.application.dto.queries import GetFincaByIdQuery, ListFincasQuery
from fincas_backend.application.dto.response import FincaResponse


@runtime_checkable
class CreateFincaUseCase(Protocol):
    """Caso de uso para registrar una nueva finca."""

    async def execute(self, command: CreateFincaCommand) -> FincaResponse: ...


@runtime_checkable
class GetFincaByIdUseCase(Protocol):
    """Caso de uso para consultar una finca por su identificador."""

    async def execute(self, query: GetFincaByIdQuery) -> FincaResponse: ...


@runtime_checkable
class ListFincasUseCase(Protocol):
    """Caso de uso para listar todas las fincas registradas."""

    async def execute(self, query: ListFincasQuery) -> list[FincaResponse]: ...


@runtime_checkable
class UpdateFincaUseCase(Protocol):
    """Caso de uso para actualizar los datos de una finca existente."""

    async def execute(self, command: UpdateFincaCommand) -> FincaResponse: ...


@runtime_checkable
class DeleteFincaUseCase(Protocol):
    """Caso de uso para eliminar una finca por su identificador."""

    async def execute(self, command: DeleteFincaCommand) -> None: ...
