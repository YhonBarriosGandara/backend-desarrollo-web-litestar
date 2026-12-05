"""Manejadores globales de excepciones HTTP para la API REST v1."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from litestar import Request, Response
from litestar.exceptions import (
    HTTPException,
    NotAuthorizedException,
    PermissionDeniedException,
    ValidationException,
)
from litestar.status_codes import (
    HTTP_400_BAD_REQUEST,
    HTTP_401_UNAUTHORIZED,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_405_METHOD_NOT_ALLOWED,
    HTTP_409_CONFLICT,
    HTTP_500_INTERNAL_SERVER_ERROR,
)

from fincas_backend.domain.exceptions import (
    DomainException,
    FincaAlreadyExistsException,
    FincaNotFoundException,
    InvalidCredentialsException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.dto.response import ApiErrorResponse

ErrorHandler = Callable[[Request[Any, Any, Any], Any], Response[ApiErrorResponse]]

_DEFAULT_ERROR_MESSAGE = "Error al procesar la solicitud."
_INTERNAL_SERVER_ERROR_MESSAGE = "Error interno del servidor."

_DEFAULT_ENGLISH_HTTP_DETAILS = frozenset(
    {
        "Bad Request",
        "Unauthorized",
        "Forbidden",
        "Not Found",
        "Method Not Allowed",
    }
)

_HTTP_STATUS_FALLBACKS: dict[int, str] = {
    HTTP_400_BAD_REQUEST: "Los datos de entrada no son válidos.",
    HTTP_401_UNAUTHORIZED: "Autenticación requerida o token inválido.",
    HTTP_403_FORBIDDEN: "No tiene permisos para realizar esta operación.",
    HTTP_404_NOT_FOUND: "Recurso no encontrado.",
    HTTP_405_METHOD_NOT_ALLOWED: "Método HTTP no permitido.",
}


def _build_error_response(status_code: int, message: str) -> Response[ApiErrorResponse]:
    return Response(
        content=ApiErrorResponse(status=status_code, message=message),
        status_code=status_code,
    )


def _extract_error_message(exc: Exception, fallback: str) -> str:
    """Extraer un mensaje legible en español sin filtrar detalles genéricos en inglés."""
    raw_message = getattr(exc, "message", None)
    if isinstance(raw_message, str) and raw_message.strip():
        return raw_message.strip()

    if isinstance(exc, HTTPException):
        detail = exc.detail.strip() if isinstance(exc.detail, str) else ""
        if (
            detail
            and detail not in _DEFAULT_ENGLISH_HTTP_DETAILS
            and not detail.startswith("Validation failed for ")
            and not detail.startswith("JSON is malformed")
        ):
            return detail
        return fallback

    text = str(exc).strip()
    return text or fallback


def _make_error_handler(
    status_code: int,
    fixed_message: str | None = None,
    *,
    fallback_message: str = _DEFAULT_ERROR_MESSAGE,
) -> ErrorHandler:
    """Construir un manejador uniforme que devuelve ApiErrorResponse para el estado HTTP dado."""

    def _handler(_: Request[Any, Any, Any], exc: Exception) -> Response[ApiErrorResponse]:
        message = (
            fixed_message
            if fixed_message is not None
            else _extract_error_message(exc, fallback_message)
        )
        return _build_error_response(status_code, message)

    return _handler


def _handle_http_exception(
    _: Request[Any, Any, Any],
    exc: HTTPException,
) -> Response[ApiErrorResponse]:
    """Convertir excepciones HTTP genéricas de Litestar evitando colisiones con 500."""
    status_code = exc.status_code
    if status_code >= HTTP_500_INTERNAL_SERVER_ERROR:
        return _build_error_response(status_code, _INTERNAL_SERVER_ERROR_MESSAGE)

    fallback = _HTTP_STATUS_FALLBACKS.get(status_code, _DEFAULT_ERROR_MESSAGE)
    message = _extract_error_message(exc, fallback)
    return _build_error_response(status_code, message)


def build_exception_handlers() -> dict[type[Exception], ErrorHandler]:
    """Construir el mapa de manejadores de excepción uniformes para Litestar."""
    return {
        UserNotFoundException: _make_error_handler(
            HTTP_404_NOT_FOUND,
            fallback_message="Usuario no encontrado.",
        ),
        FincaNotFoundException: _make_error_handler(
            HTTP_404_NOT_FOUND,
            fallback_message="Finca no encontrada.",
        ),
        UserAlreadyExistsException: _make_error_handler(
            HTTP_409_CONFLICT,
            fallback_message="El usuario ya existe.",
        ),
        FincaAlreadyExistsException: _make_error_handler(
            HTTP_409_CONFLICT,
            fallback_message="La finca ya existe.",
        ),
        InvalidCredentialsException: _make_error_handler(
            HTTP_401_UNAUTHORIZED,
            fallback_message="Credenciales inválidas.",
        ),
        DomainException: _make_error_handler(
            HTTP_400_BAD_REQUEST,
            fallback_message="Solicitud inválida por reglas de negocio.",
        ),
        NotAuthorizedException: _make_error_handler(
            HTTP_401_UNAUTHORIZED,
            fallback_message="Autenticación requerida o token inválido.",
        ),
        PermissionDeniedException: _make_error_handler(
            HTTP_403_FORBIDDEN,
            fallback_message="No tiene permisos para realizar esta operación.",
        ),
        ValidationException: _make_error_handler(
            HTTP_400_BAD_REQUEST,
            fallback_message="Los datos de entrada no son válidos.",
        ),
        HTTPException: _handle_http_exception,
        Exception: _make_error_handler(
            HTTP_500_INTERNAL_SERVER_ERROR,
            fixed_message=_INTERNAL_SERVER_ERROR_MESSAGE,
        ),
    }
