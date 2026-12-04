"""Excepción base para la capa de dominio."""


class DomainException(Exception):
    """Excepción raíz para todos los errores de reglas de negocio e invariantes del dominio."""

    def __init__(self, message: str) -> None:
        """Inicializar la excepción con un mensaje descriptivo."""
        self.message = message
        super().__init__(message)
