"""Pruebas unitarias para FincaModel y el puerto de repositorio de fincas."""

import asyncio
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import pytest

from fincas_backend.domain.exceptions import InvalidFincaDataException
from fincas_backend.domain.models import FincaModel
from fincas_backend.domain.ports.outbound import FincaRepositoryPort
from fincas_backend.domain.value_objects import (
    FincaId,
    FincaNombre,
    FincaPersonal,
    FincaProduccion,
    FincaSuperficie,
    FincaUbicacion,
)


class _FakeFincaRepository:
    def __init__(self) -> None:
        self._items: dict[str, FincaModel] = {}

    async def save(self, finca: FincaModel) -> FincaModel:
        self._items[finca.id.value] = finca
        return finca

    async def update(self, finca: FincaModel) -> FincaModel:
        self._items[finca.id.value] = finca
        return finca

    async def get_by_id(self, finca_id: FincaId) -> FincaModel | None:
        return self._items.get(finca_id.value)

    async def list_all(self) -> list[FincaModel]:
        return list(self._items.values())

    async def delete(self, finca_id: FincaId) -> bool:
        return self._items.pop(finca_id.value, None) is not None


class _IncompleteFincaRepository:
    async def save(self, finca: FincaModel) -> FincaModel:
        return finca


def _sample_vos(**overrides: Any) -> dict[str, Any]:
    return {
        "nombre": FincaNombre("El Roble"),
        "superficie": FincaSuperficie.from_hectareas(2),
        "personal": FincaPersonal("Pedro Páez", "Lucía Mora"),
        "ubicacion": FincaUbicacion(None, "Antioquia", "Rionegro"),
        "produccion": FincaProduccion(produce_frutas=True),
    } | overrides


def _sample_primitives(**overrides: Any) -> dict[str, Any]:
    return {
        "finca_id": "  finca-001 ",
        "nombre": "  La Esperanza ",
        "num_hectareas": "2.5",
        "propietario": " Carlos Ruiz ",
        "capataz": " Ana Gómez ",
        "pais": None,
        "departamento": " Bolívar ",
        "ciudad": " Cartagena ",
        "produce_leche": True,
    } | overrides


def test_finca_model_create_and_immutability() -> None:
    """create genera ID único cuando falta, respeta ID explícito y es inmutable."""
    auto_a, auto_b = FincaModel.create(**_sample_vos()), FincaModel.create(**_sample_vos())
    explicit = FincaModel.create(**_sample_vos(), finca_id=FincaId("finca-exp"))
    assert auto_a.id != auto_b.id and auto_a.created_at is None and explicit.id.value == "finca-exp"
    with pytest.raises(FrozenInstanceError):
        explicit.nombre = FincaNombre("Otro")  # type: ignore[misc]


def test_finca_model_from_primitives_and_update() -> None:
    """from_primitives calcula área y país por defecto; update conserva id y created_at."""
    created, updated_ts = datetime(2026, 4, 1, 9, 0, tzinfo=UTC), datetime(2026, 4, 2, tzinfo=UTC)
    finca = FincaModel.from_primitives(
        **_sample_primitives(created_at=created, updated_at=updated_ts)
    )
    assert finca.id == FincaId("finca-001") and finca.nombre == FincaNombre("La Esperanza")
    assert finca.superficie.num_hectareas == Decimal("2.50")
    assert finca.superficie.metros_cuadrados == Decimal("25000.00")
    assert finca.personal == FincaPersonal("Carlos Ruiz", "Ana Gómez")
    assert finca.ubicacion == FincaUbicacion("Colombia", "Bolívar", "Cartagena")
    assert finca.produccion == FincaProduccion(produce_leche=True)
    assert finca.created_at == created and finca.updated_at == updated_ts

    explicit = FincaModel.from_primitives(
        **_sample_primitives(metros_cuadrados=Decimal("25000.01"), pais="Perú")
    )
    assert explicit.superficie.metros_cuadrados == Decimal("25000.01")
    assert explicit.ubicacion.pais == "Perú"

    updated = finca.update(**_sample_vos(nombre=FincaNombre("La Esperanza II")))
    assert updated.id == finca.id and updated.created_at == created
    assert updated.superficie.metros_cuadrados == Decimal("20000.00")
    assert finca.nombre == FincaNombre("La Esperanza")


def test_finca_model_from_primitives_validates_all_attributes() -> None:
    """from_primitives valida el ID y los 12 atributos de negocio."""
    invalid_cases: dict[str, Any] = {
        "finca_id": "  ",
        "nombre": "ab",
        "num_hectareas": 0,
        "metros_cuadrados": Decimal("500"),
        "propietario": "ab",
        "capataz": "",
        "pais": 123,
        "departamento": " ",
        "ciudad": "x" * 61,
        "produce_leche": 1,
        "produce_cereales": "si",
        "produce_frutas": None,
        "produce_verduras": 0,
    }
    for field, bad_value in invalid_cases.items():
        with pytest.raises(InvalidFincaDataException):
            FincaModel.from_primitives(**_sample_primitives(**{field: bad_value}))


def test_finca_repository_port_runtime_conformance() -> None:
    """FincaRepositoryPort valida conformidad estructural y contrato CRUD asíncrono."""
    repo = _FakeFincaRepository()
    assert isinstance(repo, FincaRepositoryPort)
    assert not isinstance(_IncompleteFincaRepository(), FincaRepositoryPort)
    finca = FincaModel.from_primitives(**_sample_primitives())

    async def _exercise() -> None:
        saved = await repo.save(finca)
        assert await repo.get_by_id(saved.id) == saved
        changed = saved.update(**_sample_vos(nombre=FincaNombre("Editada")))
        assert (await repo.update(changed)).nombre == FincaNombre("Editada")
        assert await repo.list_all() == [changed]
        assert await repo.delete(saved.id) is True and await repo.delete(saved.id) is False

    asyncio.run(_exercise())
