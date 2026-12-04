"""Excepciones de la capa de dominio."""

from fincas_backend.domain.exceptions.base import DomainException
from fincas_backend.domain.exceptions.finca_exceptions import (
    FincaAlreadyExistsException,
    FincaNotFoundException,
    InvalidFincaDataException,
)
from fincas_backend.domain.exceptions.user_exceptions import (
    InvalidCredentialsException,
    InvalidUserEmailException,
    InvalidUserIdException,
    InvalidUserNameException,
    InvalidUserPasswordException,
    InvalidUserRoleException,
    InvalidUserStatusException,
    UserAlreadyExistsException,
    UserNotFoundException,
)

__all__ = [
    "DomainException",
    "FincaAlreadyExistsException",
    "FincaNotFoundException",
    "InvalidCredentialsException",
    "InvalidFincaDataException",
    "InvalidUserEmailException",
    "InvalidUserIdException",
    "InvalidUserNameException",
    "InvalidUserPasswordException",
    "InvalidUserRoleException",
    "InvalidUserStatusException",
    "UserAlreadyExistsException",
    "UserNotFoundException",
]
