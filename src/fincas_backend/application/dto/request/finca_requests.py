"""DTOs de solicitud de aplicación para la gestión de fincas."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class CreateFincaRequest:
    """Solicitud para registrar una nueva finca."""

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
class UpdateFincaRequest:
    """Solicitud para actualizar los datos de una finca existente."""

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
