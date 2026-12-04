"""Puertos de salida y contratos de persistencia para la entidad de finca."""

from typing import Protocol, runtime_checkable

from fincas_backend.domain.models import FincaModel
from fincas_backend.domain.value_objects import FincaId


@runtime_checkable
class FincaRepositoryPort(Protocol):
    """Puerto de persistencia para consultar y gestionar fincas."""

    async def save(self, finca: FincaModel) -> FincaModel:
        """Persistir una finca nueva y devolver el modelo almacenado."""
        ...

    async def update(self, finca: FincaModel) -> FincaModel:
        """Actualizar los datos de una finca existente y devolver el resultado."""
        ...

    async def get_by_id(self, finca_id: FincaId) -> FincaModel | None:
        """Obtener una finca por su identificador o devolver None si no existe."""
        ...

    async def list_all(self) -> list[FincaModel]:
        """Listar todas las fincas registradas."""
        ...

    async def delete(self, finca_id: FincaId) -> bool:
        """Eliminar una finca por su identificador e indicar si existía."""
        ...
