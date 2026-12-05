"""DTOs de respuesta para lectura desde persistencia PostgreSQL."""

from .persistence_responses import (
    FincaPersistenceResponse,
    UserPersistenceResponse,
)

__all__ = ["FincaPersistenceResponse", "UserPersistenceResponse"]
