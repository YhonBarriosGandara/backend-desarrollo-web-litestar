"""Pruebas unitarias para adaptadores de seguridad, middleware JWT y guards RBAC."""

import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import jwt
import pytest
from litestar import Litestar, Request, get
from litestar.datastructures import State
from litestar.exceptions import ImproperlyConfiguredException, NotAuthorizedException
from litestar.middleware import DefineMiddleware
from litestar.testing import TestClient

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import InvalidCredentialsException
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.ports.outbound import (
    IssuedToken,
    PasswordHasherPort,
    TokenPayload,
    TokenProviderPort,
)
from fincas_backend.domain.value_objects import HashedPassword, PlainPassword
from fincas_backend.infrastructure.security import (
    BcryptPasswordHasherAdapter,
    JwtAuthenticationMiddleware,
    JwtTokenProviderAdapter,
    require_admin,
    require_admin_or_member,
    require_admin_or_reviewer,
    require_authenticated,
    require_roles,
)

_JWT_SECRET = "clave-secreta-jwt-para-pruebas-unitarias-32-bytes"
_USER_ID = "550e8400-e29b-41d4-a716-446655440000"


def _build_user(role: UserRole = UserRole.MEMBER) -> UserModel:
    return UserModel.from_primitives(
        user_id=_USER_ID,
        name="Ana Gómez",
        email="ana@ejemplo.com",
        password_hash="$2b$12$hashSimuladoDePrueba0123456789012345678901234",
        role=role.value,
        status=UserStatus.ACTIVE.value,
    )


def _build_protected_app(
    token_provider: JwtTokenProviderAdapter,
    *,
    use_app_state: bool = False,
) -> Litestar:
    @get("/public", opt={"exclude_from_auth": True})
    async def public_route() -> dict[str, str]:
        return {"status": "public"}

    @get("/authenticated", guards=[require_authenticated])
    async def authenticated_route(request: Request[TokenPayload, str, State]) -> dict[str, str]:
        return {"user_id": request.user.user_id.value, "role": request.user.role.value}

    @get("/admin", guards=[require_admin])
    async def admin_route(request: Request[TokenPayload, str, State]) -> dict[str, str]:
        return {"role": request.user.role.value}

    @get("/admin-or-reviewer", guards=[require_admin_or_reviewer])
    async def admin_or_reviewer_route(
        request: Request[TokenPayload, str, State],
    ) -> dict[str, str]:
        return {"role": request.user.role.value}

    @get("/admin-or-member", guards=[require_admin_or_member])
    async def admin_or_member_route(
        request: Request[TokenPayload, str, State],
    ) -> dict[str, str]:
        return {"role": request.user.role.value}

    handlers = [
        public_route,
        authenticated_route,
        admin_route,
        admin_or_reviewer_route,
        admin_or_member_route,
    ]
    if use_app_state:
        return Litestar(
            route_handlers=handlers,
            middleware=[JwtAuthenticationMiddleware],
            state=State({"token_provider": token_provider}),
        )

    return Litestar(
        route_handlers=handlers,
        middleware=[DefineMiddleware(JwtAuthenticationMiddleware, token_provider=token_provider)],
    )


def test_bcrypt_password_hasher_conforms_to_port_and_verifies_passwords() -> None:
    """BcryptPasswordHasherAdapter cumple PasswordHasherPort, cifra y verifica hashes."""
    default_hasher = BcryptPasswordHasherAdapter()
    assert isinstance(default_hasher, PasswordHasherPort)

    hasher = BcryptPasswordHasherAdapter(rounds=4)
    plain = PlainPassword("ClaveSegura123")
    wrong = PlainPassword("ClaveIncorrecta9")

    hashed = hasher.hash(plain)
    assert isinstance(hashed, HashedPassword)
    assert hashed.value != plain.value
    assert hashed.value.startswith("$2")
    assert hasher.verify(plain, hashed) is True
    assert hasher.verify(wrong, hashed) is False


@pytest.mark.parametrize("malformed_hash", ["no-es-bcrypt", "$2b$12$corto", "plain-text-hash"])
def test_bcrypt_password_hasher_returns_false_for_malformed_hashes(malformed_hash: str) -> None:
    """BcryptPasswordHasherAdapter devuelve False de forma segura ante hashes malformados."""
    hasher = BcryptPasswordHasherAdapter(rounds=4)
    assert hasher.verify(PlainPassword("ClaveSegura123"), HashedPassword(malformed_hash)) is False


@pytest.mark.parametrize("invalid_rounds", [3, 32, True])
def test_bcrypt_password_hasher_rejects_invalid_rounds(invalid_rounds: Any) -> None:
    """BcryptPasswordHasherAdapter valida el rango permitido de rounds."""
    with pytest.raises(ValueError, match="rounds"):
        BcryptPasswordHasherAdapter(rounds=invalid_rounds)


def test_jwt_token_provider_conforms_to_port_and_round_trips_claims() -> None:
    """JwtTokenProviderAdapter cumple TokenProviderPort y verifica los reclamos emitidos."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET, expiration_seconds=600)
    assert isinstance(provider, TokenProviderPort)

    user = _build_user(role=UserRole.REVIEWER)
    issued = provider.create_access_token(user)

    assert isinstance(issued, IssuedToken)
    assert issued.token_type == "Bearer"
    assert issued.expires_in == 600

    raw_claims = jwt.decode(issued.access_token, _JWT_SECRET, algorithms=["HS256"])
    assert raw_claims["sub"] == _USER_ID
    assert raw_claims["email"] == "ana@ejemplo.com"
    assert raw_claims["role"] == "REVIEWER"
    assert isinstance(raw_claims["iat"], int)
    assert isinstance(raw_claims["exp"], int)
    assert raw_claims["exp"] - raw_claims["iat"] == 600

    payload = provider.verify_access_token(issued.access_token)
    assert payload == TokenPayload(
        user_id=user.id,
        email=user.email,
        role=UserRole.REVIEWER,
    )


def test_jwt_token_provider_rejects_expired_tampered_and_wrong_secret_tokens() -> None:
    """JwtTokenProviderAdapter rechaza tokens expirados, manipulados o firmados con otro secreto."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET, expiration_seconds=600)
    other_provider = JwtTokenProviderAdapter(
        secret="otro-secreto-completamente-diferente-32-bytes",
        expiration_seconds=600,
    )
    user = _build_user(role=UserRole.ADMIN)
    now_ts = int(datetime.now(UTC).timestamp())

    expired_token = jwt.encode(
        {
            "sub": _USER_ID,
            "email": "ana@ejemplo.com",
            "role": "ADMIN",
            "iat": now_ts - 120,
            "exp": now_ts - 10,
        },
        _JWT_SECRET,
        algorithm="HS256",
    )
    with pytest.raises(InvalidCredentialsException, match="no es válido o ha expirado"):
        provider.verify_access_token(expired_token)

    wrong_secret_token = other_provider.create_access_token(user).access_token
    with pytest.raises(InvalidCredentialsException, match="no es válido o ha expirado"):
        provider.verify_access_token(wrong_secret_token)

    valid_token = provider.create_access_token(user).access_token
    header, body, sig = valid_token.split(".")
    tampered_sig = ("A" if sig[0] != "A" else "B") + sig[1:]
    with pytest.raises(InvalidCredentialsException, match="no es válido o ha expirado"):
        provider.verify_access_token(f"{header}.{body}.{tampered_sig}")


@pytest.mark.parametrize("missing_claim", ["sub", "email", "role", "iat", "exp"])
def test_jwt_token_provider_rejects_tokens_missing_required_claims(missing_claim: str) -> None:
    """JwtTokenProviderAdapter exige la presencia de todos los reclamos obligatorios."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET)
    now_ts = int(datetime.now(UTC).timestamp())
    claims: dict[str, Any] = {
        "sub": _USER_ID,
        "email": "ana@ejemplo.com",
        "role": "ADMIN",
        "iat": now_ts,
        "exp": now_ts + 300,
    }
    claims.pop(missing_claim)
    token = jwt.encode(claims, _JWT_SECRET, algorithm="HS256")

    with pytest.raises(InvalidCredentialsException, match="no es válido o ha expirado"):
        provider.verify_access_token(token)


@pytest.mark.parametrize(
    "bad_claims",
    [
        {"sub": "no-es-uuid", "email": "ana@ejemplo.com", "role": "ADMIN"},
        {"sub": _USER_ID, "email": "correo-invalido", "role": "ADMIN"},
        {"sub": _USER_ID, "email": "ana@ejemplo.com", "role": "SUPERADMIN"},
    ],
)
def test_jwt_token_provider_rejects_invalid_domain_claims_and_empty_tokens(
    bad_claims: dict[str, str],
) -> None:
    """JwtTokenProviderAdapter envuelve errores de dominio y tokens vacíos."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET)
    now_ts = int(datetime.now(UTC).timestamp())
    token = jwt.encode({**bad_claims, "iat": now_ts, "exp": now_ts + 300}, _JWT_SECRET, "HS256")

    with pytest.raises(InvalidCredentialsException):
        provider.verify_access_token(token)
    with pytest.raises(InvalidCredentialsException):
        provider.verify_access_token("   ")


def test_jwt_token_provider_validates_configuration_parameters() -> None:
    """JwtTokenProviderAdapter rechaza parámetros de configuración inválidos."""
    with pytest.raises(ValueError, match="secreto"):
        JwtTokenProviderAdapter(secret="   ")
    with pytest.raises(ValueError, match="algoritmo"):
        JwtTokenProviderAdapter(secret=_JWT_SECRET, algorithm=" ")
    with pytest.raises(ValueError, match="expiración"):
        JwtTokenProviderAdapter(secret=_JWT_SECRET, expiration_seconds=0)


def test_auth_middleware_allows_public_and_rejects_missing_or_invalid_tokens() -> None:
    """Las rutas públicas no requieren token y las protegidas devuelven 401 ante fallos."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET)
    app = _build_protected_app(provider)

    with TestClient(app=app) as client:
        public_res = client.get("/public")
        assert public_res.status_code == 200
        assert public_res.json() == {"status": "public"}

        assert client.get("/authenticated").status_code == 401
        assert client.get("/admin").status_code == 401

        for bad_header in ["Basic abc", "Bearer", "Bearer   ", "Bearer uno dos", "Bearer mal"]:
            res = client.get("/authenticated", headers={"Authorization": bad_header})
            assert res.status_code == 401

        token = provider.create_access_token(_build_user(UserRole.MEMBER)).access_token
        lower_scheme_res = client.get(
            "/authenticated",
            headers={"Authorization": f"bearer {token}"},
        )
        assert lower_scheme_res.status_code == 200
        assert lower_scheme_res.json() == {"user_id": _USER_ID, "role": "MEMBER"}


def test_auth_middleware_resolves_token_provider_from_app_state() -> None:
    """JwtAuthenticationMiddleware resuelve el proveedor desde app.state cuando no se inyecta."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET)
    app = _build_protected_app(provider, use_app_state=True)
    token = provider.create_access_token(_build_user(UserRole.ADMIN)).access_token

    with TestClient(app=app) as client:
        assert client.get("/admin").status_code == 401
        res = client.get("/admin", headers={"Authorization": f"Bearer {token}"})
        assert res.status_code == 200
        assert res.json() == {"role": "ADMIN"}


@pytest.mark.parametrize(
    ("role", "endpoint", "expected_status"),
    [
        (UserRole.ADMIN, "/admin", 200),
        (UserRole.REVIEWER, "/admin", 403),
        (UserRole.MEMBER, "/admin", 403),
        (UserRole.ADMIN, "/admin-or-reviewer", 200),
        (UserRole.REVIEWER, "/admin-or-reviewer", 200),
        (UserRole.MEMBER, "/admin-or-reviewer", 403),
        (UserRole.ADMIN, "/admin-or-member", 200),
        (UserRole.MEMBER, "/admin-or-member", 200),
        (UserRole.REVIEWER, "/admin-or-member", 403),
        (UserRole.ADMIN, "/authenticated", 200),
        (UserRole.REVIEWER, "/authenticated", 200),
        (UserRole.MEMBER, "/authenticated", 200),
    ],
)
def test_rbac_guards_enforce_allowed_and_forbidden_roles(
    role: UserRole,
    endpoint: str,
    expected_status: int,
) -> None:
    """Los guards RBAC devuelven 200 para roles permitidos y 403 para roles no autorizados."""
    provider = JwtTokenProviderAdapter(secret=_JWT_SECRET)
    app = _build_protected_app(provider)
    token = provider.create_access_token(_build_user(role)).access_token

    with TestClient(app=app) as client:
        response = client.get(endpoint, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == expected_status


def test_require_roles_edge_cases() -> None:
    """require_roles exige roles no vacíos y rechaza conexiones sin TokenPayload válido."""
    with pytest.raises(ValueError, match="rol permitido"):
        require_roles()

    class _MissingUserConnection:
        @property
        def user(self) -> Any:
            raise ImproperlyConfiguredException("missing user")

    guard = require_roles(UserRole.ADMIN)
    dummy_handler: Any = SimpleNamespace()

    with pytest.raises(NotAuthorizedException):
        asyncio.run(guard(_MissingUserConnection(), dummy_handler))

    with pytest.raises(NotAuthorizedException):
        asyncio.run(guard(SimpleNamespace(user="not-a-payload"), dummy_handler))
