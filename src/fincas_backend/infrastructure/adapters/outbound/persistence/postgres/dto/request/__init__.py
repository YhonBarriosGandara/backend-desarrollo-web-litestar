"""DTOs de solicitud para escritura en persistencia PostgreSQL."""

from .persistence_requests import (
    FincaPersistenceRequest,
    UserPersistenceRequest,
)

__all__ = ["FincaPersistenceRequest", "UserPersistenceRequest"]
