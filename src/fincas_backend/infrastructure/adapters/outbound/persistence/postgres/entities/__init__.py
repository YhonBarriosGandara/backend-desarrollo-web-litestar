"""Entidades declarativas ORM de SQLAlchemy para PostgreSQL."""

from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.entities.tables import (
    Base,
    FincaEntity,
    UserEntity,
)

__all__ = ["Base", "FincaEntity", "UserEntity"]
