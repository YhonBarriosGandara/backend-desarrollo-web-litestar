"""Endpoints de verificación de estado para la API v1 y sondas de disponibilidad."""

from litestar import Controller, get
from litestar.datastructures import State
from pydantic import BaseModel

from fincas_backend.infrastructure.config.settings import AppSettings


class HealthStatusResponse(BaseModel):
    """Carga útil de estado devuelta por las sondas del servicio."""

    status: str
    service: str
    environment: str


def _build_health_response(state: State) -> HealthStatusResponse:
    settings: AppSettings = state.settings
    return HealthStatusResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


class HealthController(Controller):
    """Controlador de verificación de estado para la API v1."""

    path = "/api/v1/health"
    tags = ["Health"]
    opt = {"exclude_from_auth": True}
    security = []

    @get("/", summary="Verificación de estado de la API v1")
    async def get_health(self, state: State) -> HealthStatusResponse:
        """Devolver el estado actual del servicio para la API v1."""
        return _build_health_response(state)


@get(
    "/health",
    tags=["Health"],
    summary="Sonda raíz de estado del servicio",
    opt={"exclude_from_auth": True},
    security=[],
)
async def root_health(state: State) -> HealthStatusResponse:
    """Devolver el estado actual del servicio para sondas raíz."""
    return _build_health_response(state)
