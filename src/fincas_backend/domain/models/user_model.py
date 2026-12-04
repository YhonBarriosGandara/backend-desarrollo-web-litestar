"""Modelo de dominio para la entidad de usuario y sus transiciones de estado."""

from dataclasses import dataclass, replace
from datetime import datetime
from typing import Self

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.value_objects import HashedPassword, UserEmail, UserId, UserName


@dataclass(frozen=True, slots=True)
class UserModel:
    """Entidad inmutable de dominio que representa a un usuario del sistema."""

    id: UserId
    name: UserName
    email: UserEmail
    password: HashedPassword
    role: UserRole
    status: UserStatus
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def create(
        cls,
        *,
        name: UserName,
        email: UserEmail,
        password: HashedPassword,
        role: UserRole = UserRole.MEMBER,
        status: UserStatus = UserStatus.PENDING,
        user_id: UserId | None = None,
    ) -> Self:
        """Crear un nuevo usuario generando un identificador único cuando no se suministra."""
        return cls(
            id=user_id if user_id is not None else UserId.generate(),
            name=name,
            email=email,
            password=password,
            role=role,
            status=status,
        )

    @classmethod
    def from_primitives(
        cls,
        *,
        user_id: str,
        name: str,
        email: str,
        password_hash: str,
        role: str,
        status: str,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> Self:
        """Reconstruir el modelo de usuario validando y normalizando valores primitivos."""
        return cls(
            id=UserId(user_id),
            name=UserName(name),
            email=UserEmail(email),
            password=HashedPassword(password_hash),
            role=UserRole.from_str(role),
            status=UserStatus.from_str(status),
            created_at=created_at,
            updated_at=updated_at,
        )

    def activate(self) -> Self:
        """Devolver una copia del usuario con estado activo."""
        return replace(self, status=UserStatus.ACTIVE)

    def deactivate(self) -> Self:
        """Devolver una copia del usuario con estado inactivo."""
        return replace(self, status=UserStatus.INACTIVE)

    def block(self) -> Self:
        """Devolver una copia del usuario con estado bloqueado."""
        return replace(self, status=UserStatus.BLOCKED)

    def is_active(self) -> bool:
        """Indicar si el usuario se encuentra actualmente en estado activo."""
        return self.status == UserStatus.ACTIVE

    def update_profile(
        self,
        *,
        name: UserName,
        email: UserEmail,
        role: UserRole,
        status: UserStatus,
        password: HashedPassword | None = None,
    ) -> Self:
        """Devolver una copia actualizada conservando el identificador y la fecha de creación."""
        return replace(
            self,
            name=name,
            email=email,
            role=role,
            status=status,
            password=password if password is not None else self.password,
        )
