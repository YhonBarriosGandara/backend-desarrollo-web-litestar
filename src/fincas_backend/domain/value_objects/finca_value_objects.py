"""Objetos de valor inmutables de dominio para la entidad de finca."""

import uuid
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Self

from fincas_backend.domain.constants import (
    FINCA_DEFAULT_PAIS,
    FINCA_ID_MAX_LENGTH,
    FINCA_NOMBRE_MAX_LENGTH,
    FINCA_NOMBRE_MIN_LENGTH,
    FINCA_PERSONAL_MAX_LENGTH,
    FINCA_PERSONAL_MIN_LENGTH,
    FINCA_UBICACION_MAX_LENGTH,
    HECTARE_TO_SQM,
)
from fincas_backend.domain.exceptions import InvalidFincaDataException

_TWO_DECIMAL_PLACES = Decimal("0.01")
_SURFACE_TOLERANCE = Decimal("0.01")


def _validate_text_field(
    value: object,
    field_name: str,
    min_len: int,
    max_len: int,
) -> str:
    if not isinstance(value, str):
        raise InvalidFincaDataException.because_field_empty(field_name)

    normalized = value.strip()
    if not normalized:
        raise InvalidFincaDataException.because_field_empty(field_name)

    if not (min_len <= len(normalized) <= max_len):
        raise InvalidFincaDataException.because_length_invalid(field_name, min_len, max_len)

    return normalized


def _parse_decimal(value: object, field_name: str) -> Decimal:
    # `bool` es subclase de `int` en Python; debe rechazarse explícitamente.
    if isinstance(value, bool):
        raise InvalidFincaDataException.because_invalid_value(
            field_name,
            "no puede ser un booleano",
        )

    if isinstance(value, Decimal):
        decimal_val = value
    elif isinstance(value, int):
        decimal_val = Decimal(value)
    elif isinstance(value, float):
        decimal_val = Decimal(str(value))
    elif isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise InvalidFincaDataException.because_invalid_value(
                field_name,
                "debe ser un número decimal válido",
            )
        try:
            decimal_val = Decimal(stripped)
        except InvalidOperation as exc:
            raise InvalidFincaDataException.because_invalid_value(
                field_name,
                "debe ser un número decimal válido",
            ) from exc
    else:
        raise InvalidFincaDataException.because_invalid_value(
            field_name,
            "debe ser un valor numérico válido",
        )

    if not decimal_val.is_finite():
        raise InvalidFincaDataException.because_invalid_value(
            field_name,
            "debe ser un número finito",
        )

    return decimal_val


def _quantize_two_decimals(value: Decimal, field_name: str) -> Decimal:
    try:
        return value.quantize(_TWO_DECIMAL_PLACES, rounding=ROUND_HALF_UP)
    except InvalidOperation as exc:
        raise InvalidFincaDataException.because_invalid_value(
            field_name,
            "excede la precisión decimal soportada",
        ) from exc


def _normalize_hectareas(value: object) -> Decimal:
    raw = _parse_decimal(value, "num_hectareas")
    normalized = _quantize_two_decimals(raw, "num_hectareas")
    if normalized <= Decimal("0"):
        raise InvalidFincaDataException.because_value_must_be_positive("num_hectareas")
    return normalized


@dataclass(frozen=True, slots=True)
class FincaId:
    """Identificador único inmutable para una finca."""

    value: str

    def __post_init__(self) -> None:
        """Validar que el identificador no esté vacío ni supere la longitud máxima."""
        normalized = _validate_text_field(self.value, "id", 1, FINCA_ID_MAX_LENGTH)
        object.__setattr__(self, "value", normalized)

    @classmethod
    def generate(cls) -> Self:
        """Generar un nuevo identificador de finca UUID v4."""
        return cls(str(uuid.uuid4()))

    def __str__(self) -> str:
        """Devolver la representación textual del identificador."""
        return self.value


@dataclass(frozen=True, slots=True)
class FincaNombre:
    """Nombre validado y normalizado de una finca."""

    value: str

    def __post_init__(self) -> None:
        """Recortar espacios y validar los límites de longitud del nombre."""
        normalized = _validate_text_field(
            self.value,
            "nombre",
            FINCA_NOMBRE_MIN_LENGTH,
            FINCA_NOMBRE_MAX_LENGTH,
        )
        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        """Devolver el nombre normalizado de la finca."""
        return self.value


@dataclass(frozen=True, slots=True)
class FincaSuperficie:
    """Superficie de una finca en hectáreas y metros cuadrados consistentes."""

    num_hectareas: Decimal
    metros_cuadrados: Decimal | None = None

    def __post_init__(self) -> None:
        """Normalizar las hectáreas y calcular o validar los metros cuadrados."""
        normalized_hectareas = _normalize_hectareas(self.num_hectareas)
        expected_sqm = _quantize_two_decimals(
            normalized_hectareas * HECTARE_TO_SQM,
            "num_hectareas",
        )

        if self.metros_cuadrados is None:
            normalized_sqm = expected_sqm
        else:
            raw_sqm = _parse_decimal(self.metros_cuadrados, "metros_cuadrados")
            if raw_sqm <= Decimal("0"):
                normalized_sqm = expected_sqm
            else:
                normalized_sqm = _quantize_two_decimals(raw_sqm, "metros_cuadrados")
                if abs(normalized_sqm - expected_sqm) > _SURFACE_TOLERANCE:
                    raise InvalidFincaDataException.because_surface_mismatch(
                        normalized_hectareas,
                        normalized_sqm,
                    )

        object.__setattr__(self, "num_hectareas", normalized_hectareas)
        object.__setattr__(self, "metros_cuadrados", normalized_sqm)

    @classmethod
    def from_hectareas(cls, num_hectareas: Decimal | int | float | str) -> Self:
        """Crear una superficie calculando los metros cuadrados desde las hectáreas."""
        normalized_hectareas = _normalize_hectareas(num_hectareas)
        metros_cuadrados = _quantize_two_decimals(
            normalized_hectareas * HECTARE_TO_SQM,
            "num_hectareas",
        )
        return cls(num_hectareas=normalized_hectareas, metros_cuadrados=metros_cuadrados)


@dataclass(frozen=True, slots=True)
class FincaPersonal:
    """Responsables principales asignados a la operación de una finca."""

    propietario: str
    capataz: str

    def __post_init__(self) -> None:
        """Validar y normalizar el nombre del propietario y del capataz."""
        propietario = _validate_text_field(
            self.propietario,
            "propietario",
            FINCA_PERSONAL_MIN_LENGTH,
            FINCA_PERSONAL_MAX_LENGTH,
        )
        capataz = _validate_text_field(
            self.capataz,
            "capataz",
            FINCA_PERSONAL_MIN_LENGTH,
            FINCA_PERSONAL_MAX_LENGTH,
        )
        object.__setattr__(self, "propietario", propietario)
        object.__setattr__(self, "capataz", capataz)


@dataclass(frozen=True, slots=True)
class FincaUbicacion:
    """Ubicación geográfica validada y normalizada de una finca."""

    pais: str | None
    departamento: str
    ciudad: str

    def __post_init__(self) -> None:
        """Aplicar país por defecto si falta y validar longitud de cada componente."""
        if self.pais is None:
            raw_pais = FINCA_DEFAULT_PAIS
        elif isinstance(self.pais, str):
            raw_pais = self.pais.strip() or FINCA_DEFAULT_PAIS
        else:
            raise InvalidFincaDataException.because_invalid_value(
                "pais",
                "debe ser una cadena de texto o nulo",
            )

        pais = _validate_text_field(raw_pais, "pais", 1, FINCA_UBICACION_MAX_LENGTH)
        departamento = _validate_text_field(
            self.departamento,
            "departamento",
            1,
            FINCA_UBICACION_MAX_LENGTH,
        )
        ciudad = _validate_text_field(
            self.ciudad,
            "ciudad",
            1,
            FINCA_UBICACION_MAX_LENGTH,
        )
        object.__setattr__(self, "pais", pais)
        object.__setattr__(self, "departamento", departamento)
        object.__setattr__(self, "ciudad", ciudad)


@dataclass(frozen=True, slots=True)
class FincaProduccion:
    """Indicadores booleanos de los tipos de producción de una finca."""

    produce_leche: bool = False
    produce_cereales: bool = False
    produce_frutas: bool = False
    produce_verduras: bool = False

    def __post_init__(self) -> None:
        """Validar que todos los indicadores de producción sean booleanos estrictos."""
        flags = (
            ("produce_leche", self.produce_leche),
            ("produce_cereales", self.produce_cereales),
            ("produce_frutas", self.produce_frutas),
            ("produce_verduras", self.produce_verduras),
        )
        for field_name, flag in flags:
            if not isinstance(flag, bool):
                raise InvalidFincaDataException.because_invalid_value(
                    field_name,
                    "debe ser un valor booleano",
                )
