"""Pruebas unitarias para DTOs REST v1, mapeadores y manejadores de excepciones."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from litestar import Litestar, get, post
from litestar.exceptions import (
    NotAuthorizedException,
    PermissionDeniedException,
    ValidationException,
)
from litestar.params import JSONBody
from litestar.testing import TestClient
from pydantic import BaseModel

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    CreateUserCommand,
    LoginCommand,
    RegisterUserCommand,
    UpdateFincaCommand,
    UpdateUserCommand,
)
from fincas_backend.application.dto.response import (
    AuthTokenResponse,
    FincaResponse,
    UserResponse,
)
from fincas_backend.domain.exceptions import (
    DomainException,
    FincaAlreadyExistsException,
    FincaNotFoundException,
    InvalidCredentialsException,
    InvalidFincaDataException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.dto import (
    ApiErrorResponse,
    AuthTokenRestResponse,
    CreateFincaRestRequest,
    CreateUserRestRequest,
    FincaRestResponse,
    LoginRestRequest,
    RegisterRestRequest,
    UpdateFincaRestRequest,
    UpdateUserRestRequest,
    UserRestResponse,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.exception_handlers import (
    build_exception_handlers,
)
from fincas_backend.infrastructure.entrypoints.rest.v1.mappers import (
    AuthUserRestMapper,
    FincaRestMapper,
)

_USER_ID = "550e8400-e29b-41d4-a716-446655440000"
_FINCA_ID = "550e8400-e29b-41d4-a716-446655440001"
_NOW = datetime(2026, 1, 15, 14, 30, tzinfo=UTC)


class _SamplePayload(BaseModel):
    count: int


def _build_exception_test_app() -> Litestar:
    @get("/finca-not-found")
    async def finca_not_found() -> dict[str, str]:
        raise FincaNotFoundException.because_id_not_found(_FINCA_ID)

    @get("/user-not-found")
    async def user_not_found() -> dict[str, str]:
        raise UserNotFoundException.because_id_not_found(_USER_ID)

    @get("/user-exists")
    async def user_exists() -> dict[str, str]:
        raise UserAlreadyExistsException.because_email_exists("camila@agrocolombia.example")

    @get("/finca-exists")
    async def finca_exists() -> dict[str, str]:
        raise FincaAlreadyExistsException.because_id_exists(_FINCA_ID)

    @get("/invalid-credentials")
    async def invalid_credentials() -> dict[str, str]:
        raise InvalidCredentialsException.because_invalid_credentials()

    @get("/domain-error")
    async def domain_error() -> dict[str, str]:
        raise DomainException("Regla de negocio incumplida.")

    @get("/domain-subclass-error")
    async def domain_subclass_error() -> dict[str, str]:
        raise InvalidFincaDataException.because_value_must_be_positive("num_hectareas")

    @get("/not-authorized")
    async def not_authorized() -> dict[str, str]:
        raise NotAuthorizedException("Autenticación requerida o token inválido.")

    @get("/not-authorized-default")
    async def not_authorized_default() -> dict[str, str]:
        raise NotAuthorizedException()

    @get("/permission-denied")
    async def permission_denied() -> dict[str, str]:
        raise PermissionDeniedException("No tiene permisos para realizar esta operación.")

    @get("/permission-denied-default")
    async def permission_denied_default() -> dict[str, str]:
        raise PermissionDeniedException()

    @get("/validation-explicit")
    async def validation_explicit() -> dict[str, str]:
        raise ValidationException("El parámetro solicitado no es válido.")

    @post("/validation-body")
    async def validation_body(data: JSONBody[_SamplePayload]) -> dict[str, int]:
        return {"count": data.count}

    @get("/unexpected-error")
    async def unexpected_error() -> dict[str, str]:
        raise RuntimeError("secret internal detail")

    return Litestar(
        route_handlers=[
            finca_not_found,
            user_not_found,
            user_exists,
            finca_exists,
            invalid_credentials,
            domain_error,
            domain_subclass_error,
            not_authorized,
            not_authorized_default,
            permission_denied,
            permission_denied_default,
            validation_explicit,
            validation_body,
            unexpected_error,
        ],
        exception_handlers=build_exception_handlers(),
        debug=False,
    )


def test_rest_dtos_preserve_whitespace_hide_secrets_and_expose_openapi_descriptions() -> None:
    """Los DTOs preservan espacios, ocultan secretos en repr y documentan campos OpenAPI."""
    secret_value = "ClaveTemporalNoReal!"
    register_req = RegisterRestRequest(
        name="  Camila Mendoza  ",
        email="  camila@agrocolombia.example ",
        password=secret_value,
    )
    login_req = LoginRestRequest(email="camila@agrocolombia.example", password=secret_value)
    create_req = CreateUserRestRequest(
        name="Carlos Restrepo",
        email="carlos@agrocolombia.example",
        password=secret_value,
        role="REVIEWER",
    )
    update_req = UpdateUserRestRequest(
        name="Carlos Restrepo",
        email="carlos@agrocolombia.example",
        role="ADMIN",
        status="ACTIVE",
        password=secret_value,
    )

    assert register_req.name == "  Camila Mendoza  "
    assert register_req.email == "  camila@agrocolombia.example "
    assert create_req.status == "PENDING"
    for req in (register_req, login_req, create_req, update_req):
        assert secret_value not in repr(req)

    schema = CreateFincaRestRequest.model_json_schema()
    assert "example" in schema
    assert schema["properties"]["nombre"]["description"]


def test_auth_user_rest_mapper_maps_requests_and_responses_without_password() -> None:
    """AuthUserRestMapper convierte solicitudes a comandos y respuestas sin campo password."""
    register_cmd = AuthUserRestMapper.to_register_command(
        RegisterRestRequest(
            name="Camila Mendoza",
            email="camila@agrocolombia.example",
            password="ClaveSeguraRegistro1!",
        )
    )
    assert register_cmd == RegisterUserCommand(
        name="Camila Mendoza",
        email="camila@agrocolombia.example",
        password="ClaveSeguraRegistro1!",
    )

    login_cmd = AuthUserRestMapper.to_login_command(
        LoginRestRequest(email="camila@agrocolombia.example", password="ClaveSeguraLogin1!")
    )
    assert login_cmd == LoginCommand(
        email="camila@agrocolombia.example",
        password="ClaveSeguraLogin1!",
    )

    create_cmd = AuthUserRestMapper.to_create_command(
        CreateUserRestRequest(
            name="Carlos Restrepo",
            email="carlos@agrocolombia.example",
            password="ClaveSeguraCreacion1!",
            role="REVIEWER",
            status="ACTIVE",
        )
    )
    assert create_cmd == CreateUserCommand(
        name="Carlos Restrepo",
        email="carlos@agrocolombia.example",
        password="ClaveSeguraCreacion1!",
        role="REVIEWER",
        status="ACTIVE",
    )

    update_cmd = AuthUserRestMapper.to_update_command(
        _USER_ID,
        UpdateUserRestRequest(
            name="Carlos Editado",
            email="carlos@agrocolombia.example",
            role="ADMIN",
            status="ACTIVE",
            password=None,
        ),
    )
    assert update_cmd == UpdateUserCommand(
        user_id=_USER_ID,
        name="Carlos Editado",
        email="carlos@agrocolombia.example",
        role="ADMIN",
        status="ACTIVE",
        password=None,
    )

    app_user = UserResponse(
        id=_USER_ID,
        name="Camila Mendoza",
        email="camila@agrocolombia.example",
        role="MEMBER",
        status="ACTIVE",
        created_at=_NOW,
        updated_at=_NOW,
    )
    rest_user = AuthUserRestMapper.to_user_response(app_user)
    assert isinstance(rest_user, UserRestResponse)
    assert rest_user.id == _USER_ID
    assert rest_user.name == "Camila Mendoza"
    assert rest_user.email == "camila@agrocolombia.example"
    assert rest_user.role == "MEMBER"
    assert rest_user.status == "ACTIVE"
    assert rest_user.created_at == _NOW
    assert rest_user.updated_at == _NOW
    assert not hasattr(rest_user, "password")
    assert not hasattr(rest_user, "password_hash")
    assert "password" not in UserRestResponse.model_fields
    assert "password_hash" not in UserRestResponse.model_fields

    rest_auth = AuthUserRestMapper.to_auth_response(
        AuthTokenResponse(
            access_token="token-simulado-pruebas",
            token_type="Bearer",
            expires_in=3600,
            user=app_user,
        )
    )
    assert isinstance(rest_auth, AuthTokenRestResponse)
    assert rest_auth.access_token == "token-simulado-pruebas"
    assert rest_auth.token_type == "Bearer"
    assert rest_auth.expires_in == 3600
    assert rest_auth.user == rest_user
    assert "token-simulado-pruebas" not in repr(rest_auth)


def test_finca_rest_mapper_maps_commands_and_response() -> None:
    """FincaRestMapper convierte solicitudes REST de finca y respuestas de aplicación."""
    create_cmd = FincaRestMapper.to_create_command(
        CreateFincaRestRequest(
            nombre="Finca El Cafetal",
            num_hectareas=Decimal("24.50"),
            propietario="Mateo Valencia",
            capataz="Jorge Salazar",
            departamento="Antioquia",
            ciudad="Jardín",
            pais="Colombia",
            produce_leche=True,
            produce_cereales=False,
            produce_frutas=True,
            produce_verduras=False,
            id=_FINCA_ID,
        )
    )
    assert create_cmd == CreateFincaCommand(
        nombre="Finca El Cafetal",
        num_hectareas=Decimal("24.50"),
        propietario="Mateo Valencia",
        capataz="Jorge Salazar",
        departamento="Antioquia",
        ciudad="Jardín",
        pais="Colombia",
        produce_leche=True,
        produce_cereales=False,
        produce_frutas=True,
        produce_verduras=False,
        finca_id=_FINCA_ID,
    )

    update_cmd = FincaRestMapper.to_update_command(
        _FINCA_ID,
        UpdateFincaRestRequest(
            nombre="Finca El Cafetal Norte",
            num_hectareas=Decimal("30.00"),
            propietario="Mateo Valencia",
            capataz="Jorge Salazar",
            departamento="Antioquia",
            ciudad="Jardín",
            pais=None,
            produce_leche=False,
            produce_cereales=True,
            produce_frutas=False,
            produce_verduras=True,
        ),
    )
    assert update_cmd == UpdateFincaCommand(
        finca_id=_FINCA_ID,
        nombre="Finca El Cafetal Norte",
        num_hectareas=Decimal("30.00"),
        propietario="Mateo Valencia",
        capataz="Jorge Salazar",
        departamento="Antioquia",
        ciudad="Jardín",
        pais=None,
        produce_leche=False,
        produce_cereales=True,
        produce_frutas=False,
        produce_verduras=True,
    )

    rest_finca = FincaRestMapper.to_finca_response(
        FincaResponse(
            id=_FINCA_ID,
            nombre="Finca El Cafetal",
            num_hectareas=Decimal("24.50"),
            metros_cuadrados=Decimal("245000.00"),
            propietario="Mateo Valencia",
            capataz="Jorge Salazar",
            pais="Colombia",
            departamento="Antioquia",
            ciudad="Jardín",
            produce_leche=True,
            produce_cereales=False,
            produce_frutas=True,
            produce_verduras=False,
            created_at=_NOW,
            updated_at=_NOW,
        )
    )
    assert isinstance(rest_finca, FincaRestResponse)
    assert rest_finca.id == _FINCA_ID
    assert rest_finca.num_hectareas == Decimal("24.50")
    assert rest_finca.metros_cuadrados == Decimal("245000.00")
    assert rest_finca.pais == "Colombia"
    assert rest_finca.produce_leche is True
    assert rest_finca.produce_frutas is True
    assert rest_finca.created_at == _NOW
    assert rest_finca.updated_at == _NOW


@pytest.mark.parametrize(
    ("path", "expected_status", "expected_fragment"),
    [
        ("/finca-not-found", 404, _FINCA_ID),
        ("/user-not-found", 404, _USER_ID),
        ("/user-exists", 409, "camila@agrocolombia.example"),
        ("/finca-exists", 409, _FINCA_ID),
        ("/invalid-credentials", 401, "credenciales"),
        ("/domain-error", 400, "Regla de negocio incumplida."),
        ("/domain-subclass-error", 400, "num_hectareas"),
        ("/not-authorized", 401, "Autenticación requerida"),
        ("/not-authorized-default", 401, "Autenticación requerida"),
        ("/permission-denied", 403, "No tiene permisos"),
        ("/permission-denied-default", 403, "No tiene permisos"),
        ("/validation-explicit", 400, "El parámetro solicitado no es válido."),
        ("/ruta-inexistente", 404, "no encontrado"),
    ],
)
def test_exception_handlers_return_uniform_api_error_response(
    path: str,
    expected_status: int,
    expected_fragment: str,
) -> None:
    """Los manejadores devuelven códigos HTTP exactos y el contrato uniforme ApiErrorResponse."""
    app = _build_exception_test_app()
    with TestClient(app=app, raise_server_exceptions=False) as client:
        response = client.get(path)

    assert response.status_code == expected_status
    if path == "/finca-not-found":
        assert response.status_code != 400

    payload = ApiErrorResponse.model_validate(response.json())
    assert payload.status == expected_status
    assert expected_fragment.lower() in payload.message.lower()


def test_exception_handlers_handle_litestar_request_validation_and_hide_internal_errors() -> None:
    """La validación de Litestar retorna 400 en español y los errores 500 ocultan detalles."""
    app = _build_exception_test_app()
    with TestClient(app=app, raise_server_exceptions=False) as client:
        validation_res = client.post("/validation-body", json={"count": "no-es-entero"})
        assert validation_res.status_code == 400
        validation_body = ApiErrorResponse.model_validate(validation_res.json())
        assert validation_body.status == 400
        assert validation_body.message == "Los datos de entrada no son válidos."

        error_res = client.get("/unexpected-error")
        assert error_res.status_code == 500
        assert "secret internal detail" not in error_res.text
        error_body = ApiErrorResponse.model_validate(error_res.json())
        assert error_body.status == 500
        assert error_body.message == "Error interno del servidor."
