"""DTOs de respuesta de aplicación para la gestión de fincas."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class FincaResponse:
    """Representación de salida de una finca registrada."""

    id: str
    nombre: str
    num_hectareas: Decimal
    metros_cuadrados: Decimal
    propietario: str
    capataz: str
    pais: str
    departamento: str
    ciudad: str
    produce_leche: bool
    produce_cereales: bool
    produce_frutas: bool
    produce_verduras: bool
    created_at: datetime | None = None
    updated_at: datetime | None = None
