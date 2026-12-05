"""Adaptador de emisión y verificación de tokens JWT mediante PyJWT."""

from datetime import UTC, datetime

import jwt

from fincas_backend.domain.enums import UserRole
from fincas_backend.domain.exceptions import DomainException, InvalidCredentialsException
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.ports.outbound import IssuedToken, TokenPayload
from fincas_backend.domain.value_objects import UserEmail, UserId

_REQUIRED_CLAIMS = ["sub", "email", "role", "exp", "iat"]


class JwtTokenProviderAdapter:
    """Implementación de TokenProviderPort respaldada por tokens JWT firmados."""

    def __init__(
        self,
        *,
        secret: str,
        algorithm: str = "HS256",
        expiration_seconds: int = 900,
    ) -> None:
        """Inicializar el proveedor JWT validando el secreto, algoritmo y expiración."""
        if not isinstance(secret, str) or not secret.strip():
            raise ValueError("El secreto JWT no puede estar vacío.")
        if not isinstance(algorithm, str) or not algorithm.strip():
            raise ValueError("El algoritmo JWT no puede estar vacío.")
        if (
            isinstance(expiration_seconds, bool)
            or not isinstance(expiration_seconds, int)
            or expiration_seconds <= 0
        ):
            raise ValueError("El tiempo de expiración del token debe ser mayor que cero.")

        self._secret = secret
        self._algorithm = algorithm.strip()
        self._expiration_seconds = expiration_seconds

    def create_access_token(self, user: UserModel) -> IssuedToken:
        """Emitir un token de acceso JWT con los reclamos estándar del usuario."""
        issued_at = int(datetime.now(UTC).timestamp())
        expires_at = issued_at + self._expiration_seconds
        claims = {
            "sub": user.id.value,
            "email": user.email.value,
            "role": user.role.value,
            "iat": issued_at,
            "exp": expires_at,
        }
        encoded_token = jwt.encode(claims, self._secret, algorithm=self._algorithm)
        return IssuedToken(access_token=encoded_token, expires_in=self._expiration_seconds)

    def verify_access_token(self, token: str) -> TokenPayload:
        """Validar la firma, expiración y reclamos obligatorios de un token JWT."""
        if not isinstance(token, str) or not token.strip():
            raise InvalidCredentialsException("El token de acceso no es válido o ha expirado.")

        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": _REQUIRED_CLAIMS},
            )
            return TokenPayload(
                user_id=UserId(claims["sub"]),
                email=UserEmail(claims["email"]),
                role=UserRole.from_str(claims["role"]),
            )
        except (jwt.PyJWTError, DomainException, ValueError, TypeError) as exc:
            raise InvalidCredentialsException(
                "El token de acceso no es válido o ha expirado."
            ) from exc
