"""Pruebas unitarias para DTOs request/response y FincaApplicationMapper."""

import uuid
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from fincas_backend.application.dto.command import CreateFincaCommand, UpdateFincaCommand
from fincas_backend.application.dto.request import CreateFincaRequest, UpdateFincaRequest
from fincas_backend.application.dto.response import FincaResponse
from fincas_backend.application.mappers import FincaApplicationMapper

_FID = "550e8400-e29b-41d4-a716-446655440000"
_M = FincaApplicationMapper


def test_request_to_command_and_immutability() -> None:
    """Convierte solicitudes a comandos preservando valores por defecto y explícitos."""
    c_req = CreateFincaRequest("Palma", Decimal("12.5"), "Ana", "Leo", "Sucre", "Tolú")
    c_id = CreateFincaRequest("Sol", 4, "Ana", "Leo", "Sucre", "Tolú", finca_id=_FID)
    u_req = UpdateFincaRequest("Roble", 20, "Ana", "Pedro", "Sucre", "Sincelejo", "Perú", True)
    assert _M.to_create_command(c_req) == CreateFincaCommand(
        "Palma", Decimal("12.5"), "Ana", "Leo", "Sucre", "Tolú"
    )
    assert _M.to_create_command(c_id).finca_id == _FID
    assert _M.to_update_command(_FID, u_req) == UpdateFincaCommand(
        _FID, "Roble", 20, "Ana", "Pedro", "Sucre", "Sincelejo", "Perú", True
    )
    for dto, attr in ((c_req, "nombre"), (u_req, "ciudad")):
        with pytest.raises(FrozenInstanceError):
            setattr(dto, attr, "Otra")


def test_from_create_command_to_model_explicit_and_generated_id() -> None:
    """Calcula metros cuadrados, aplica país por defecto y respeta ID explícito o UUID."""
    explicit = _M.from_create_command_to_model(
        CreateFincaCommand("  Sol ", "12.5", "Ana", "Leo", "Sucre", "Tolú", finca_id=_FID)
    )
    generated = _M.from_create_command_to_model(
        CreateFincaCommand("Sol", 3, "Carlos", "Mario", "Antioquia", "Rionegro", "Ecuador", True)
    )
    assert explicit.id.value == _FID and explicit.nombre.value == "Sol"
    assert explicit.ubicacion.pais == "Colombia" and explicit.produccion.produce_leche is False
    assert explicit.superficie.num_hectareas == Decimal("12.50")
    assert explicit.superficie.metros_cuadrados == Decimal("125000.00")
    assert uuid.UUID(generated.id.value).version == 4 and generated.id.value != _FID
    assert (generated.ubicacion.pais, generated.produccion.produce_leche) == ("Ecuador", True)


def test_from_update_command_to_model_preserves_identity_and_recalculates_sqm() -> None:
    """Conserva id y created_at mientras actualiza datos y recalcula metros cuadrados."""
    created = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
    base_cmd = CreateFincaCommand("Inicial", 5, "Ana", "Leo", "Sucre", "Tolú", finca_id=_FID)
    existing = replace(_M.from_create_command_to_model(base_cmd), created_at=created)
    cmd = UpdateFincaCommand(_FID, "Nueva", "8.25", "Ana M", "Jorge", "Córdoba", "Montería")
    updated = _M.from_update_command_to_model(cmd, existing)
    assert updated.id == existing.id and updated.created_at == created
    assert updated.nombre.value == "Nueva" and updated.ubicacion.pais == "Colombia"
    assert updated.superficie.num_hectareas == Decimal("8.25")
    assert updated.superficie.metros_cuadrados == Decimal("82500.00")


def test_to_response_maps_all_fields() -> None:
    """Transforma el modelo de finca en un FincaResponse plano e inmutable."""
    ts1, ts2 = datetime(2026, 4, 1, 9, 0, tzinfo=UTC), datetime(2026, 4, 2, 10, 0, tzinfo=UTC)
    cmd = CreateFincaCommand(
        "Sol", 4, "Ana", "Leo", "Sucre", "Tolú", "Colombia", False, True, False, True, _FID
    )
    model = replace(_M.from_create_command_to_model(cmd), created_at=ts1, updated_at=ts2)
    resp = _M.to_response(model)
    assert isinstance(resp, FincaResponse)
    assert (resp.id, resp.nombre, resp.propietario, resp.capataz) == (_FID, "Sol", "Ana", "Leo")
    assert (resp.num_hectareas, resp.metros_cuadrados) == (Decimal("4.00"), Decimal("40000.00"))
    assert (resp.pais, resp.departamento, resp.ciudad) == ("Colombia", "Sucre", "Tolú")
    assert (resp.produce_leche, resp.produce_cereales) == (False, True)
    assert (resp.produce_frutas, resp.produce_verduras) == (False, True)
    assert (resp.created_at, resp.updated_at) == (ts1, ts2)
    with pytest.raises(FrozenInstanceError):
        resp.pais = "Perú"  # type: ignore[misc]
