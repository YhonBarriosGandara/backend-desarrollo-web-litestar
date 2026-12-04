"""Excepciones de dominio específicas para la entidad de finca y su ciclo de vida."""

from decimal import Decimal
from typing import Self

from fincas_backend.domain.exceptions.base import DomainException


class InvalidFincaDataException(DomainException):
    """Se lanza cuando los datos de una finca incumplen las invariantes del dominio."""

    @classmethod
    def because_field_empty(cls, field_name: str) -> Self:
        """Crear excepción cuando un campo obligatorio de la finca está vacío."""
        return cls(f"El campo '{field_name}' de la finca no puede estar vacío.")

    @classmethod
    def because_value_must_be_positive(cls, field_name: str) -> Self:
        """Crear excepción cuando un campo numérico de la finca no es mayor que cero."""
        return cls(f"El campo '{field_name}' de la finca debe ser mayor que cero.")

    @classmethod
    def because_length_invalid(cls, field_name: str, min_len: int, max_len: int) -> Self:
        """Crear excepción cuando un campo de texto excede o no alcanza el rango permitido."""
        return cls(
            f"El campo '{field_name}' de la finca debe tener entre {min_len} y {max_len} "
            "caracteres."
        )

    @classmethod
    def because_surface_mismatch(
        cls,
        num_hectareas: Decimal,
        metros_cuadrados: Decimal,
    ) -> Self:
        """Crear excepción cuando metros cuadrados no coincide con hectáreas."""
        return cls(
            f"La superficie en metros cuadrados ({metros_cuadrados}) no coincide con "
            f"las hectáreas ({num_hectareas})."
        )

    @classmethod
    def because_invalid_value(cls, field_name: str, detail: str) -> Self:
        """Crear excepción cuando un campo de la finca contiene un valor inválido."""
        return cls(f"El valor de '{field_name}' de la finca no es válido: {detail.rstrip('.')}.")


class FincaNotFoundException(DomainException):
    """Se lanza cuando no existe una finca para el identificador consultado."""

    @classmethod
    def because_id_not_found(cls, finca_id: str) -> Self:
        """Crear excepción cuando no se encuentra una finca por su identificador."""
        return cls(f"No se encontró ninguna finca con el identificador '{finca_id}'.")


class FincaAlreadyExistsException(DomainException):
    """Se lanza al intentar registrar una finca con un identificador ya existente."""

    @classmethod
    def because_id_exists(cls, finca_id: str) -> Self:
        """Crear excepción cuando ya existe una finca con el identificador indicado."""
        return cls(f"Ya existe una finca registrada con el identificador '{finca_id}'.")
