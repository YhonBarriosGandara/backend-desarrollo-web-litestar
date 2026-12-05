"""DTOs de solicitud de persistencia para mapear modelos de dominio hacia entidades ORM."""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class UserPersistenceRequest:
    """Carga útil de escritura en persistencia para la entidad de usuario."""

    id: str
    name: str
    email: str
    password: str = field(repr=False)
    role: str
    status: str = "PENDING"


@dataclass(frozen=True, slots=True)
class FincaPersistenceRequest:
    """Carga útil de escritura en persistencia para la entidad de finca."""

    id: str
    nombre: str
    num_hectareas: Decimal
    metros_cuadrados: Decimal
    propietario: str
    capataz: str
    pais: str
    departamento: str
    ciudad: str
    produce_leche: bool = False
    produce_cereales: bool = False
    produce_frutas: bool = False
    produce_verduras: bool = False
