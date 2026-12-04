"""Excepciones de dominio específicas para la entidad de usuario y su ciclo de vida."""

from typing import Self

from fincas_backend.domain.exceptions.base import DomainException


class InvalidUserIdException(DomainException):
    """Se lanza cuando el identificador de usuario está vacío o no es un UUID válido."""

    @classmethod
    def because_empty(cls) -> Self:
        """Crear excepción cuando el identificador del usuario está vacío."""
        return cls("El identificador del usuario no puede estar vacío.")

    @classmethod
    def because_invalid_uuid(cls, value: str) -> Self:
        """Crear excepción cuando el identificador no cumple el formato UUID."""
        return cls(f"El identificador del usuario no es un UUID válido: '{value}'.")


class InvalidUserNameException(DomainException):
    """Se lanza cuando el nombre del usuario incumple las reglas de longitud o contenido."""

    @classmethod
    def because_empty(cls) -> Self:
        """Crear excepción cuando el nombre del usuario está vacío."""
        return cls("El nombre del usuario no puede estar vacío.")

    @classmethod
    def because_length_invalid(cls, min_len: int, max_len: int) -> Self:
        """Crear excepción cuando el nombre no respeta el rango de longitud permitido."""
        return cls(f"El nombre del usuario debe tener entre {min_len} y {max_len} caracteres.")


class InvalidUserEmailException(DomainException):
    """Se lanza cuando el correo electrónico del usuario está vacío o tiene formato inválido."""

    @classmethod
    def because_empty(cls) -> Self:
        """Crear excepción cuando el correo electrónico del usuario está vacío."""
        return cls("El correo electrónico del usuario no puede estar vacío.")

    @classmethod
    def because_invalid_format(cls, email: str) -> Self:
        """Crear excepción cuando el formato del correo electrónico no es válido."""
        return cls(f"El formato del correo electrónico '{email}' no es válido.")


class InvalidUserPasswordException(DomainException):
    """Se lanza cuando la contraseña del usuario está vacía o no cumple la longitud mínima."""

    @classmethod
    def because_empty(cls) -> Self:
        """Crear excepción cuando la contraseña del usuario está vacía."""
        return cls("La contraseña del usuario no puede estar vacía.")

    @classmethod
    def because_too_short(cls, min_len: int) -> Self:
        """Crear excepción cuando la contraseña es más corta que la longitud mínima."""
        return cls(f"La contraseña del usuario debe tener al menos {min_len} caracteres.")


class InvalidUserRoleException(DomainException):
    """Se lanza cuando el rol de usuario no pertenece a los roles permitidos."""

    @classmethod
    def because_invalid(cls, role: str) -> Self:
        """Crear excepción cuando el valor de rol proporcionado no es válido."""
        return cls(f"El rol de usuario '{role}' no es válido.")


class InvalidUserStatusException(DomainException):
    """Se lanza cuando el estado de usuario no pertenece a los estados permitidos."""

    @classmethod
    def because_invalid(cls, status: str) -> Self:
        """Crear excepción cuando el valor de estado proporcionado no es válido."""
        return cls(f"El estado de usuario '{status}' no es válido.")


class UserAlreadyExistsException(DomainException):
    """Se lanza al intentar registrar un usuario con un correo ya existente."""

    @classmethod
    def because_email_exists(cls, email: str) -> Self:
        """Crear excepción cuando ya existe un usuario con el correo indicado."""
        return cls(f"Ya existe un usuario registrado con el correo electrónico '{email}'.")


class UserNotFoundException(DomainException):
    """Se lanza cuando no existe un usuario para el identificador consultado."""

    @classmethod
    def because_id_not_found(cls, user_id: str) -> Self:
        """Crear excepción cuando no se encuentra un usuario por su identificador."""
        return cls(f"No se encontró ningún usuario con el identificador '{user_id}'.")


class InvalidCredentialsException(DomainException):
    """Se lanza cuando falla la autenticación por credenciales inválidas o usuario inactivo."""

    @classmethod
    def because_invalid_credentials(cls) -> Self:
        """Crear excepción cuando las credenciales ingresadas son incorrectas."""
        return cls("Las credenciales proporcionadas no son válidas.")

    @classmethod
    def because_user_not_active(cls) -> Self:
        """Crear excepción cuando el usuario intenta autenticarse sin estar activo."""
        return cls("La cuenta del usuario no se encuentra activa.")
