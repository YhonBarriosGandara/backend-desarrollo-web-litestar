"""Pruebas unitarias para constantes, excepciones y objetos de valor de finca."""

import uuid
from dataclasses import FrozenInstanceError
from decimal import Decimal
from typing import Any

import pytest

from fincas_backend.domain.constants import (
    FINCA_DEFAULT_PAIS,
    FINCA_ID_MAX_LENGTH,
    FINCA_NOMBRE_MAX_LENGTH,
    FINCA_NOMBRE_MIN_LENGTH,
    FINCA_PERSONAL_MAX_LENGTH,
    FINCA_PERSONAL_MIN_LENGTH,
    FINCA_UBICACION_MAX_LENGTH,
)
from fincas_backend.domain.exceptions import (
    DomainException,
    FincaAlreadyExistsException,
    FincaNotFoundException,
    InvalidFincaDataException,
)
from fincas_backend.domain.value_objects import (
    FincaId,
    FincaNombre,
    FincaPersonal,
    FincaProduccion,
    FincaSuperficie,
    FincaUbicacion,
)


def test_finca_id_and_nombre_validation() -> None:
    """FincaId y FincaNombre validan límites, normalizan espacios y mantienen inmutabilidad."""
    first, second = FincaId.generate(), FincaId.generate()
    assert first.value != second.value and str(uuid.UUID(first.value)) == first.value
    assert str(FincaId("  finca-01  ")) == "finca-01"
    assert len(FincaId("a" * FINCA_ID_MAX_LENGTH).value) == FINCA_ID_MAX_LENGTH
    with pytest.raises(FrozenInstanceError):
        first.value = "otro-id"  # type: ignore[misc]
    for bad_id in ("", "   ", None, 123, "x" * (FINCA_ID_MAX_LENGTH + 1)):
        with pytest.raises(InvalidFincaDataException):
            FincaId(bad_id)  # type: ignore[arg-type]

    assert str(FincaNombre("  La Esperanza  ")) == "La Esperanza"
    assert len(FincaNombre("a" * FINCA_NOMBRE_MIN_LENGTH).value) == FINCA_NOMBRE_MIN_LENGTH
    assert len(FincaNombre("b" * FINCA_NOMBRE_MAX_LENGTH).value) == FINCA_NOMBRE_MAX_LENGTH
    for bad_nombre in ("", "  ", None, 99, "ab", "x" * (FINCA_NOMBRE_MAX_LENGTH + 1)):
        with pytest.raises(InvalidFincaDataException):
            FincaNombre(bad_nombre)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("raw_ha", "raw_sqm", "expected_ha", "expected_sqm"),
    [
        (Decimal("2.5"), None, Decimal("2.50"), Decimal("25000.00")),
        ("3.125", Decimal("0"), Decimal("3.13"), Decimal("31300.00")),
        (2, Decimal("-5"), Decimal("2.00"), Decimal("20000.00")),
        (1.5, Decimal("15000.01"), Decimal("1.50"), Decimal("15000.01")),
    ],
)
def test_finca_superficie_valid_and_tolerance(
    raw_ha: Any, raw_sqm: Decimal | None, expected_ha: Decimal, expected_sqm: Decimal
) -> None:
    """FincaSuperficie calcula hectareas * 10000 y admite tolerancia <= 0.01."""
    sup = FincaSuperficie(raw_ha, raw_sqm)
    assert (sup.num_hectareas, sup.metros_cuadrados) == (expected_ha, expected_sqm)
    from_ha = FincaSuperficie.from_hectareas(raw_ha)
    assert from_ha.num_hectareas == expected_ha
    assert from_ha.metros_cuadrados == (expected_ha * Decimal("10000")).quantize(Decimal("0.01"))


@pytest.mark.parametrize(
    ("raw_ha", "raw_sqm"),
    [
        (True, None),
        (Decimal("2"), False),
        (Decimal("NaN"), None),
        (float("inf"), None),
        ("invalido", None),
        ("", None),
        (0, None),
        (Decimal("-1.5"), None),
        (Decimal("0.001"), None),
        (Decimal("2.5"), Decimal("25000.02")),
        (Decimal("2.5"), "no-numero"),
    ],
)
def test_finca_superficie_rejects_invalid_inputs(raw_ha: Any, raw_sqm: Any) -> None:
    """FincaSuperficie rechaza booleanos, no finitos, no positivos y desajustes > 0.01."""
    with pytest.raises(InvalidFincaDataException):
        FincaSuperficie(raw_ha, raw_sqm)


def test_finca_personal_and_ubicacion() -> None:
    """FincaPersonal y FincaUbicacion validan rangos y aplican país por defecto."""
    personal = FincaPersonal("  Carlos Ruiz  ", "  Ana Gómez  ")
    assert (personal.propietario, personal.capataz) == ("Carlos Ruiz", "Ana Gómez")
    assert FincaPersonal("a" * FINCA_PERSONAL_MIN_LENGTH, "b" * FINCA_PERSONAL_MAX_LENGTH)
    for bad in ("", "  ", None, "ab", "x" * (FINCA_PERSONAL_MAX_LENGTH + 1)):
        with pytest.raises(InvalidFincaDataException):
            FincaPersonal(bad, "Capataz Válido")  # type: ignore[arg-type]
        with pytest.raises(InvalidFincaDataException):
            FincaPersonal("Propietario Válido", bad)  # type: ignore[arg-type]

    assert FincaUbicacion(None, "  Bolívar ", " Cartagena ").pais == FINCA_DEFAULT_PAIS
    assert FincaUbicacion("   ", "Antioquia", "Medellín").pais == FINCA_DEFAULT_PAIS
    custom = FincaUbicacion(" Perú ", "Cusco", "Urubamba")
    assert (custom.pais, custom.departamento, custom.ciudad) == ("Perú", "Cusco", "Urubamba")
    assert FincaUbicacion("a" * 60, "b" * 60, "c" * FINCA_UBICACION_MAX_LENGTH)
    for args in [
        (123, "Bolívar", "Cartagena"),
        ("x" * 61, "Bolívar", "Cartagena"),
        (None, "", "Cartagena"),
        (None, "x" * 61, "Cartagena"),
        (None, "Bolívar", "   "),
        (None, "Bolívar", "x" * 61),
    ]:
        with pytest.raises(InvalidFincaDataException):
            FincaUbicacion(*args)  # type: ignore[arg-type]


def test_finca_produccion_and_exceptions() -> None:
    """FincaProduccion exige booleanos y las excepciones de finca heredan DomainException."""
    prod = FincaProduccion()
    flags = ("produce_leche", "produce_cereales", "produce_frutas", "produce_verduras")
    assert all(getattr(prod, field) is False for field in flags)
    assert FincaProduccion(produce_leche=True, produce_frutas=True).produce_leche is True
    for field in flags:
        for invalid in (1, 0, "true", None):
            with pytest.raises(InvalidFincaDataException):
                FincaProduccion(**{field: invalid})  # type: ignore[arg-type]

    mismatch_exc = InvalidFincaDataException.because_surface_mismatch(Decimal("2"), Decimal("500"))
    cases: list[tuple[DomainException, list[str]]] = [
        (InvalidFincaDataException.because_field_empty("nombre"), ["nombre", "vacío"]),
        (InvalidFincaDataException.because_value_must_be_positive("num_hectareas"), ["mayor"]),
        (InvalidFincaDataException.because_length_invalid("ciudad", 1, 60), ["ciudad", "1", "60"]),
        (mismatch_exc, ["2", "500"]),
        (InvalidFincaDataException.because_invalid_value("pais", "inválido"), ["pais"]),
        (FincaNotFoundException.because_id_not_found("finca-1"), ["finca-1"]),
        (FincaAlreadyExistsException.because_id_exists("finca-1"), ["finca-1"]),
    ]
    for exc, fragments in cases:
        assert isinstance(exc, DomainException) and exc.message == str(exc)
        for fragment in fragments:
            assert fragment in exc.message
