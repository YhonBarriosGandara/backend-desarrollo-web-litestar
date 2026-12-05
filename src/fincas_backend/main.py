"""Punto de entrada de la aplicación y configuración de la fábrica de Litestar."""

import uvicorn
from litestar import Litestar
from litestar.config.cors import CORSConfig
from litestar.datastructures import State
from litestar.middleware import DefineMiddleware
from litestar.openapi.config import OpenAPIConfig
from litestar.openapi.plugins import SwaggerRenderPlugin
from litestar.openapi.spec import Components, SecurityScheme

from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.config import init_schema
from fincas_backend.infrastructure.config.container import AppContainer, build_container
from fincas_backend.infrastructure.config.settings import AppSettings
from fincas_backend.infrastructure.entrypoints.rest.v1.controllers import (
    AuthController,
    FincaController,
    HealthController,
    UserController,
    root_health,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.exception_handlers import (
    build_exception_handlers,
)
from fincas_backend.infrastructure.security import JwtAuthenticationMiddleware

_OPENAPI_DESCRIPTION = (
    "API REST v1 para la gestión de usuarios y fincas con arquitectura hexagonal.\n\n"
    "Rutas disponibles:\n"
    "- Públicas: `/health`, `/api/v1/health`, `/api/v1/auth/register` y `/api/v1/auth/login`.\n"
    "- Protegidas con RBAC: `/api/v1/users` y `/api/v1/fincas`.\n\n"
    "Autenticación: obtenga un token mediante `POST /api/v1/auth/login` y envíelo en cada "
    "solicitud protegida usando el encabezado `Authorization: Bearer <token>`."
)


def build_openapi_config(settings: AppSettings) -> OpenAPIConfig:
    """Construir la configuración de documentación OpenAPI y Swagger."""
    return OpenAPIConfig(
        title=settings.app_name,
        version="1.0.0",
        path="/docs",
        description=_OPENAPI_DESCRIPTION,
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


def create_app(
    settings: AppSettings | None = None,
    *,
    container: AppContainer | None = None,
    init_db_on_startup: bool = True,
) -> Litestar:
    """Crear y configurar la instancia de la aplicación Litestar."""
    if settings is not None:
        app_settings = settings
    elif container is not None:
        app_settings = container.settings
    else:
        app_settings = AppSettings()

    app_container = container or build_container(app_settings)
    cors_config = CORSConfig(allow_origins=app_settings.cors_origins)
    auth_middleware = DefineMiddleware(
        JwtAuthenticationMiddleware,
        exclude=["^/health$", "^/api/v1/health$", "^/docs", "^/api/v1/auth/"],
    )

    async def _on_startup(app: Litestar) -> None:
        active_container: AppContainer = app.state.container
        await init_schema(active_container.engine)

    async def _on_shutdown(app: Litestar) -> None:
        active_container: AppContainer = app.state.container
        await active_container.engine.dispose()

    return Litestar(
        route_handlers=[
            HealthController,
            root_health,
            AuthController,
            UserController,
            FincaController,
        ],
        cors_config=cors_config,
        middleware=[auth_middleware],
        state=State(
            {
                "settings": app_settings,
                "container": app_container,
                "token_provider": app_container.token_provider,
            }
        ),
        exception_handlers=build_exception_handlers(),
        openapi_config=build_openapi_config(app_settings),
        on_startup=[_on_startup] if init_db_on_startup else [],
        on_shutdown=[_on_shutdown],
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
