"""Puertos de salida y estructuras de contrato para usuarios y autenticación."""

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

from fincas_backend.domain.enums import UserRole
from fincas_backend.domain.models import UserModel
from fincas_backend.domain.value_objects import HashedPassword, PlainPassword, UserEmail, UserId


@dataclass(frozen=True, slots=True)
class TokenPayload:
    """Datos esenciales extraídos de un token de acceso verificado."""

    user_id: UserId
    email: UserEmail
    role: UserRole


@dataclass(frozen=True, slots=True)
class IssuedToken:
    """Representación del token de acceso emitido tras una autenticación exitosa."""

    access_token: str = field(repr=False)
    expires_in: int
    token_type: str = "Bearer"

    def __repr__(self) -> str:
        """Ocultar el token de acceso en representaciones de depuración o registro."""
        return (
            f"IssuedToken(access_token='***', expires_in={self.expires_in!r}, "
            f"token_type={self.token_type!r})"
        )


@runtime_checkable
class UserRepositoryPort(Protocol):
    """Puerto de persistencia para consultar y gestionar usuarios."""

    async def save(self, user: UserModel) -> UserModel:
        """Persistir un usuario nuevo y devolver el modelo almacenado."""
        ...

    async def update(self, user: UserModel) -> UserModel:
        """Actualizar los datos de un usuario existente y devolver el resultado."""
        ...

    async def get_by_id(self, user_id: UserId) -> UserModel | None:
        """Obtener un usuario por su identificador o devolver None si no existe."""
        ...

    async def get_by_email(self, email: UserEmail) -> UserModel | None:
        """Obtener un usuario por su correo electrónico o devolver None si no existe."""
        ...

    async def list_all(self) -> list[UserModel]:
        """Listar todos los usuarios registrados."""
        ...

    async def delete(self, user_id: UserId) -> bool:
        """Eliminar un usuario por su identificador e indicar si existía."""
        ...


@runtime_checkable
class PasswordHasherPort(Protocol):
    """Puerto criptográfico para generar y verificar hashes de contraseñas."""

    def hash(self, plain_password: PlainPassword) -> HashedPassword:
        """Calcular el hash seguro de una contraseña en texto plano."""
        ...

    def verify(self, plain_password: PlainPassword, hashed_password: HashedPassword) -> bool:
        """Verificar si una contraseña en texto plano coincide con su hash almacenado."""
        ...


@runtime_checkable
class TokenProviderPort(Protocol):
    """Puerto para emitir y validar tokens de acceso de autenticación."""

    def create_access_token(self, user: UserModel) -> IssuedToken:
        """Emitir un token de acceso para el usuario autenticado."""
        ...

    def verify_access_token(self, token: str) -> TokenPayload:
        """Validar un token de acceso y devolver su carga útil tipada."""
        ...
