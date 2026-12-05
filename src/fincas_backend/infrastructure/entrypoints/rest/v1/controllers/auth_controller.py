"""Controlador REST v1 para el registro público y la autenticación mediante JWT."""

from litestar import Controller, post
from litestar.datastructures import State
from litestar.params import JSONBody
from litestar.status_codes import HTTP_200_OK, HTTP_201_CREATED

from fincas_backend.infrastructure.config.container import AppContainer
from fincas_backend.infrastructure.entrypoints.rest.v1.dto import (
    AuthTokenRestResponse,
    LoginRestRequest,
    RegisterRestRequest,
    UserRestResponse,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.mappers import AuthUserRestMapper


class AuthController(Controller):
    """Expone los endpoints públicos de registro e inicio de sesión."""

    path = "/api/v1/auth"
    tags = ["Autenticación"]
    opt = {"exclude_from_auth": True}
    security = []

    @post("/register", status_code=HTTP_201_CREATED, summary="Registrar usuario común")
    async def register(
        self,
        data: JSONBody[RegisterRestRequest],
        state: State,
    ) -> UserRestResponse:
        """Registrar públicamente una cuenta nueva con rol MEMBER y estado ACTIVE."""
        container: AppContainer = state.container
        command = AuthUserRestMapper.to_register_command(data)
        user = await container.register_user_use_case.execute(command)
        return AuthUserRestMapper.to_user_response(user)

    @post("/login", status_code=HTTP_200_OK, summary="Iniciar sesión y obtener JWT")
    async def login(
        self,
        data: JSONBody[LoginRestRequest],
        state: State,
    ) -> AuthTokenRestResponse:
        """Validar credenciales y emitir un token de acceso JWT Bearer."""
        container: AppContainer = state.container
        command = AuthUserRestMapper.to_login_command(data)
        auth_token = await container.login_use_case.execute(command)
        return AuthUserRestMapper.to_auth_response(auth_token)
