"""Pruebas unitarias para los servicios CRUDL de fincas y sus contratos."""

import asyncio
import uuid
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from fincas_backend.application.dto.command import (
    CreateFincaCommand,
    DeleteFincaCommand,
    UpdateFincaCommand,
)
from fincas_backend.application.dto.queries import GetFincaByIdQuery, ListFincasQuery
from fincas_backend.application.dto.response import FincaResponse
from fincas_backend.application.mappers import FincaApplicationMapper
from fincas_backend.application.ports.inbound import (
    CreateFincaUseCase,
    DeleteFincaUseCase,
    GetFincaByIdUseCase,
    ListFincasUseCase,
    UpdateFincaUseCase,
)
from fincas_backend.application.services import (
    CreateFincaService,
    DeleteFincaService,
    GetFincaByIdService,
    ListFincasService,
    UpdateFincaService,
)
from fincas_backend.domain.exceptions import (
    FincaAlreadyExistsException,
    FincaNotFoundException,
    InvalidFincaDataException,
)
from fincas_backend.domain.models import FincaModel
from fincas_backend.domain.ports.outbound import FincaRepositoryPort
from fincas_backend.domain.value_objects import FincaId

_FID_1 = "550e8400-e29b-41d4-a716-446655440000"
_FID_2 = "660e8400-e29b-41d4-a716-446655440000"
_FID_MISSING = "770e8400-e29b-41d4-a716-446655440000"
_TS = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)
_run = asyncio.run


class _FakeFincaRepo:
    def __init__(self, *fincas: FincaModel) -> None:
        self._fincas = {f.id.value: f for f in fincas}

    async def save(self, finca: FincaModel) -> FincaModel:
        self._fincas[finca.id.value] = finca
        return finca

    async def update(self, finca: FincaModel) -> FincaModel:
        self._fincas[finca.id.value] = finca
        return finca

    async def get_by_id(self, finca_id: FincaId) -> FincaModel | None:
        return self._fincas.get(finca_id.value)

    async def list_all(self) -> list[FincaModel]:
        return list(self._fincas.values())

    async def delete(self, finca_id: FincaId) -> bool:
        return self._fincas.pop(finca_id.value, None) is not None


def _finca(fid: str = _FID_1, nombre: str = "La Palma") -> FincaModel:
    cmd = CreateFincaCommand(nombre, "5.00", "Ana", "Leo", "Sucre", "Tolú", finca_id=fid)
    return replace(FincaApplicationMapper.from_create_command_to_model(cmd), created_at=_TS)


def test_finca_services_conform_to_inbound_use_case_protocols() -> None:
    """Los servicios de fincas implementan estructuralmente sus protocolos UseCase."""
    repo = _FakeFincaRepo()
    assert isinstance(repo, FincaRepositoryPort)
    assert isinstance(CreateFincaService(repo), CreateFincaUseCase)
    assert isinstance(GetFincaByIdService(repo), GetFincaByIdUseCase)
    assert isinstance(ListFincasService(repo), ListFincasUseCase)
    assert isinstance(UpdateFincaService(repo), UpdateFincaUseCase)
    assert isinstance(DeleteFincaService(repo), DeleteFincaUseCase)


def test_create_finca_generates_uuid_accepts_explicit_id_and_rejects_duplicate() -> None:
    """Crea finca con UUID automático o explícito y rechaza identificador duplicado."""
    repo = _FakeFincaRepo()
    svc, crt = CreateFincaService(repo), CreateFincaCommand
    auto = _run(svc.execute(crt("El Sol", "12.5", "Ana", "Leo", "Sucre", "Tolú")))
    explicit = _run(svc.execute(crt("Roble", 4, "Ana", "Leo", "Sucre", "Tolú", finca_id=_FID_1)))
    assert isinstance(auto, FincaResponse) and uuid.UUID(auto.id).version == 4
    assert (auto.pais, auto.metros_cuadrados) == ("Colombia", Decimal("125000.00"))
    assert explicit.id == _FID_1 and _run(repo.get_by_id(FincaId(_FID_1))) is not None
    with pytest.raises(FincaAlreadyExistsException):
        _run(svc.execute(crt("Duplicada", 2, "Ana", "Leo", "Sucre", "Tolú", finca_id=_FID_1)))


def test_get_finca_by_id_returns_found_or_raises_domain_errors() -> None:
    """Retorna la finca encontrada o lanza error de dominio si falta o es inválida."""
    svc = GetFincaByIdService(_FakeFincaRepo(_finca(_FID_1)))
    found = _run(svc.execute(GetFincaByIdQuery(_FID_1)))
    assert found.id == _FID_1 and found.nombre == "La Palma"
    assert found.metros_cuadrados == Decimal("50000.00")
    with pytest.raises(FincaNotFoundException):
        _run(svc.execute(GetFincaByIdQuery(_FID_MISSING)))
    with pytest.raises(InvalidFincaDataException):
        _run(svc.execute(GetFincaByIdQuery("   ")))


def test_list_fincas_returns_empty_or_mapped_responses() -> None:
    """Devuelve lista vacía o todas las fincas mapeadas a FincaResponse."""
    assert _run(ListFincasService(_FakeFincaRepo()).execute(ListFincasQuery())) == []
    repo = _FakeFincaRepo(_finca(_FID_1, "Palma"), _finca(_FID_2, "Ceiba"))
    listed = _run(ListFincasService(repo).execute(ListFincasQuery()))
    assert [(f.id, f.nombre) for f in listed] == [(_FID_1, "Palma"), (_FID_2, "Ceiba")]


def test_update_finca_recalculates_surface_and_rejects_missing_id() -> None:
    """Actualiza datos recalculando metros cuadrados y falla si el ID no existe."""
    initial = _finca(_FID_1)
    repo = _FakeFincaRepo(initial)
    svc = UpdateFincaService(repo)
    cmd = UpdateFincaCommand(_FID_1, "Nueva", "8.25", "Ana M", "Jorge", "Córdoba", "Montería")
    updated = _run(svc.execute(cmd))
    assert updated.id == _FID_1 and updated.created_at == initial.created_at
    assert updated.nombre == "Nueva" and updated.num_hectareas == Decimal("8.25")
    assert updated.metros_cuadrados == Decimal("82500.00")
    stored = _run(repo.get_by_id(FincaId(_FID_1)))
    assert stored is not None and stored.superficie.metros_cuadrados == Decimal("82500.00")
    with pytest.raises(FincaNotFoundException):
        _run(svc.execute(UpdateFincaCommand(_FID_MISSING, "X", 1, "Ana", "Leo", "Sucre", "Tolú")))


def test_delete_finca_removes_existing_or_raises_not_found() -> None:
    """Elimina una finca existente y lanza FincaNotFoundException cuando no existe."""
    repo = _FakeFincaRepo(_finca(_FID_1))
    svc = DeleteFincaService(repo)
    assert _run(svc.execute(DeleteFincaCommand(_FID_1))) is None
    assert _run(repo.get_by_id(FincaId(_FID_1))) is None
    with pytest.raises(FincaNotFoundException):
        _run(svc.execute(DeleteFincaCommand(_FID_1)))
