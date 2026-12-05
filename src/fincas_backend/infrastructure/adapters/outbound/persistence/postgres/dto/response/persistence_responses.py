"""DTOs de respuesta de persistencia para reconstruir modelos de dominio desde el ORM."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class UserPersistenceResponse:
    """Representación de lectura desde persistencia para un usuario almacenado."""

    id: str
    name: str
    email: str
    password: str = field(repr=False)
    role: str
    status: str
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class FincaPersistenceResponse:
    """Representación de lectura desde persistencia para una finca almacenada."""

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
