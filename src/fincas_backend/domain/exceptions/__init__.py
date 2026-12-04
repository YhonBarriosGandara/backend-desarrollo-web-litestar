"""Excepciones de la capa de dominio."""

from fincas_backend.domain.exceptions.base import DomainException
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
    "InvalidCredentialsException",
    "InvalidUserEmailException",
    "InvalidUserIdException",
    "InvalidUserNameException",
    "InvalidUserPasswordException",
    "InvalidUserRoleException",
    "InvalidUserStatusException",
    "UserAlreadyExistsException",
    "UserNotFoundException",
]
