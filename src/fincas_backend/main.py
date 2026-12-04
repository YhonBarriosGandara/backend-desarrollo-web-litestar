"""Punto de entrada de la aplicación y configuración de la fábrica de Litestar."""

import uvicorn
from litestar import Litestar
from litestar.config.cors import CORSConfig
from litestar.datastructures import State
from litestar.openapi.config import OpenAPIConfig
from litestar.openapi.plugins import SwaggerRenderPlugin
from litestar.openapi.spec import Components, SecurityScheme

from fincas_backend.infrastructure.config.settings import AppSettings
from fincas_backend.infrastructure.entrypoints.rest.v1.controllers.health_controller import (
    HealthController,
    root_health,
)


def build_openapi_config(settings: AppSettings) -> OpenAPIConfig:
    """Construir la configuración de documentación OpenAPI y Swagger."""
    return OpenAPIConfig(
        title=settings.app_name,
        version="1.0.0",
        path="/docs",
        render_plugins=[SwaggerRenderPlugin()],
        components=Components(
            security_schemes={
                "BearerAuth": SecurityScheme(
                    type="http",
                    scheme="bearer",
                    bearer_format="JWT",
                    description="Enviar el token JWT como: Bearer <token>",
                )
            }
        ),
    )


def create_app(settings: AppSettings | None = None) -> Litestar:
    """Crear y configurar la instancia de la aplicación Litestar."""
    app_settings = settings or AppSettings()
    cors_config = CORSConfig(allow_origins=app_settings.cors_origins)

    return Litestar(
        route_handlers=[HealthController, root_health],
        cors_config=cors_config,
        state=State({"settings": app_settings}),
        openapi_config=build_openapi_config(app_settings),
    )


def run() -> None:
    """Cargar la configuración en tiempo de ejecución e iniciar el servidor ASGI Uvicorn."""
    settings = AppSettings()
    uvicorn.run(
        "fincas_backend.main:create_app",
        factory=True,
        host=settings.app_host,
        port=settings.app_port,
    )
