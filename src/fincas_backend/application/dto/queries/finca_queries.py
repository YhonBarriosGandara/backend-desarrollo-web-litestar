"""Consultas de aplicación para la lectura de fincas."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetFincaByIdQuery:
    """Consulta para obtener una finca por su identificador."""

    finca_id: str


@dataclass(frozen=True, slots=True)
class ListFincasQuery:
    """Consulta para listar todas las fincas registradas."""
