"""Controladores de la API REST v1."""

from fincas_backend.infrastructure.entrypoints.rest.v1.controllers.auth_controller import (
    AuthController,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.controllers.finca_controller import (
    FincaController,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.controllers.health_controller import (
    HealthController,
    root_health,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.controllers.user_controller import (
    UserController,
)

__all__ = [
    "AuthController",
    "FincaController",
    "HealthController",
    "UserController",
    "root_health",
]
