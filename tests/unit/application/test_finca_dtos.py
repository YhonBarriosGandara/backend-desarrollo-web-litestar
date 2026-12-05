"""Pruebas unitarias para los DTOs de comandos y consultas de fincas."""

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    DeleteFincaCommand,
    UpdateFincaCommand,
)
from fincas_backend.application.dto.queries import GetFincaByIdQuery, ListFincasQuery


def test_finca_commands_defaults_and_values() -> None:
    """Los comandos aplican valores por defecto y conservan los explícitos."""
    created = CreateFincaCommand("Paraíso", Decimal("18.5"), "Ana", "Luis", "Bolívar", "Turbaco")
    full = CreateFincaCommand(
        "Sol", 12, "Ana", "Luis", "Bolívar", "Arjona", "Colombia", True, False, True, True, "f-9"
    )
    updated = UpdateFincaCommand("f-1", "Esperanza", 25.0, "Ana", "Pedro", "Sucre", "Sincelejo")
    deleted = DeleteFincaCommand("f-1")

    for cmd in (created, updated):
        assert cmd.pais is None
        flags = (cmd.produce_leche, cmd.produce_cereales, cmd.produce_frutas, cmd.produce_verduras)
        assert flags == (False, False, False, False)

    assert created.finca_id is None
    assert (full.pais, full.finca_id) == ("Colombia", "f-9")
    flags = (full.produce_leche, full.produce_cereales, full.produce_frutas, full.produce_verduras)
    assert flags == (True, False, True, True)
    assert (created.num_hectareas, deleted.finca_id) == (Decimal("18.5"), "f-1")


def test_finca_queries_and_immutability() -> None:
    """Los comandos y consultas de finca son inmutables y preservan sus atributos."""
    query_by_id = GetFincaByIdQuery("f-1")
    list_query = ListFincasQuery()
    created = CreateFincaCommand("Roble", "10.5", "Carlos", "Mario", "Córdoba", "Montería")
    updated = UpdateFincaCommand("f-1", "Roble", 10, "Carlos", "Mario", "Córdoba", "Montería")
    deleted = DeleteFincaCommand("f-1")

    assert query_by_id.finca_id == "f-1"
    assert isinstance(list_query, ListFincasQuery)

    for dto, attr in (
        (created, "nombre"),
        (updated, "ciudad"),
        (deleted, "finca_id"),
        (query_by_id, "finca_id"),
    ):
        with pytest.raises(FrozenInstanceError):
            setattr(dto, attr, "nuevo")
