"""Middleware de autenticación JWT y guards de autorización RBAC para Litestar."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from litestar.connection import ASGIConnection
from litestar.exceptions import (
    ImproperlyConfiguredException,
    NotAuthorizedException,
    PermissionDeniedException,
)
from litestar.middleware.authentication import (
    AbstractAuthenticationMiddleware,
    AuthenticationResult,
)

from fincas_backend.domain.enums import UserRole
from fincas_backend.domain.exceptions import InvalidCredentialsException
from fincas_backend.domain.ports.outbound import TokenPayload, TokenProviderPort

if TYPE_CHECKING:
    from litestar.handlers.base import BaseRouteHandler
    from litestar.types import ASGIApp, Guard, Method, Scopes

_INVALID_AUTH_MESSAGE = "Autenticación requerida o token inválido."
_FORBIDDEN_MESSAGE = "No tiene permisos para realizar esta operación."


class JwtAuthenticationMiddleware(AbstractAuthenticationMiddleware):
    """Middleware de Litestar que autentica solicitudes mediante tokens JWT Bearer."""

    __slots__ = ("_token_provider",)

    def __init__(
        self,
        app: ASGIApp,
        token_provider: TokenProviderPort | None = None,
        exclude: str | list[str] | None = None,
        exclude_from_auth_key: str = "exclude_from_auth",
        exclude_http_methods: Sequence[Method] | None = None,
        scopes: Scopes | None = None,
    ) -> None:
        """Configurar el middleware JWT con un proveedor explícito o resuelto desde app.state."""
        super().__init__(
            app=app,
            exclude=exclude,
            exclude_from_auth_key=exclude_from_auth_key,
            exclude_http_methods=exclude_http_methods,
            scopes=scopes,
        )
        self._token_provider = token_provider

    def _resolve_token_provider(
        self,
        connection: ASGIConnection[Any, Any, Any, Any],
    ) -> TokenProviderPort:
        provider = self._token_provider or getattr(connection.app.state, "token_provider", None)
        if provider is None:
            raise ImproperlyConfiguredException(
                "No se ha configurado un proveedor de tokens JWT en el middleware ni en app.state."
            )
        return provider

    @staticmethod
    def _extract_bearer_token(connection: ASGIConnection[Any, Any, Any, Any]) -> str:
        authorization = connection.headers.get("authorization")
        if not authorization:
            raise NotAuthorizedException(_INVALID_AUTH_MESSAGE)

        scheme, separator, raw_token = authorization.strip().partition(" ")
        token = raw_token.strip()
        if (
            not separator
            or scheme.lower() != "bearer"
            or not token
            or any(c.isspace() for c in token)
        ):
            raise NotAuthorizedException(_INVALID_AUTH_MESSAGE)

        return token

    async def authenticate_request(
        self,
        connection: ASGIConnection[Any, Any, Any, Any],
    ) -> AuthenticationResult:
        """Validar el encabezado Authorization Bearer y adjuntar el TokenPayload al scope."""
        raw_token = self._extract_bearer_token(connection)
        token_provider = self._resolve_token_provider(connection)

        try:
            payload = token_provider.verify_access_token(raw_token)
        except InvalidCredentialsException as exc:
            raise NotAuthorizedException(_INVALID_AUTH_MESSAGE) from exc

        return AuthenticationResult(user=payload, auth=raw_token)


def require_roles(*allowed_roles: UserRole) -> Guard:
    """Construir un guard de Litestar que restringe el acceso según los roles permitidos."""
    if not allowed_roles:
        raise ValueError("Debe especificar al menos un rol permitido para el guard.")

    allowed_role_set = frozenset(allowed_roles)

    async def _role_guard(
        connection: ASGIConnection[Any, Any, Any, Any],
        _: BaseRouteHandler,
    ) -> None:
        try:
            user = connection.user
        except ImproperlyConfiguredException as exc:
            raise NotAuthorizedException(_INVALID_AUTH_MESSAGE) from exc

        if not isinstance(user, TokenPayload):
            raise NotAuthorizedException(_INVALID_AUTH_MESSAGE)

        if user.role not in allowed_role_set:
            raise PermissionDeniedException(_FORBIDDEN_MESSAGE)

    return _role_guard


require_admin: Guard = require_roles(UserRole.ADMIN)
require_admin_or_reviewer: Guard = require_roles(UserRole.ADMIN, UserRole.REVIEWER)
require_admin_or_member: Guard = require_roles(UserRole.ADMIN, UserRole.MEMBER)
require_authenticated: Guard = require_roles(*UserRole)
