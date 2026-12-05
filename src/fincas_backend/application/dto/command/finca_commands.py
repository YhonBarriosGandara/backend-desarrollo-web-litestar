"""Comandos de aplicación para la gestión de fincas."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class CreateFincaCommand:
    """Datos de entrada para crear una finca."""

    nombre: str
    num_hectareas: Decimal | int | float | str
    propietario: str
    capataz: str
    departamento: str
    ciudad: str
    pais: str | None = None
    produce_leche: bool = False
    produce_cereales: bool = False
    produce_frutas: bool = False
    produce_verduras: bool = False
    finca_id: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateFincaCommand:
    """Datos de entrada para actualizar una finca existente."""

    finca_id: str
    nombre: str
    num_hectareas: Decimal | int | float | str
    propietario: str
    capataz: str
    departamento: str
    ciudad: str
    pais: str | None = None
    produce_leche: bool = False
    produce_cereales: bool = False
    produce_frutas: bool = False
    produce_verduras: bool = False


@dataclass(frozen=True, slots=True)
class DeleteFincaCommand:
    """Datos de entrada para eliminar una finca por su identificador."""

    finca_id: str
