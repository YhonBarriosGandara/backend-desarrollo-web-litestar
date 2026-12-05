"""Pruebas unitarias para configuración de base de datos, entidades ORM y mapeadores."""

import asyncio
import ssl
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import inspect, select

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import (
    InvalidFincaDataException,
    InvalidUserRoleException,
)
from fincas_backend.domain.models import FincaModel, UserModel
from fincas_backend.domain.value_objects import (
    FincaId,
    FincaNombre,
    FincaPersonal,
    FincaProduccion,
    FincaSuperficie,
    FincaUbicacion,
    HashedPassword,
    UserEmail,
    UserId,
    UserName,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.config import (
    create_db_engine,
    create_session_factory,
    init_schema,
    prepare_async_database_config,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.dto.request import (
    FincaPersistenceRequest,
    UserPersistenceRequest,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.dto.response import (
    FincaPersistenceResponse,
    UserPersistenceResponse,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.entities import (
    FincaEntity,
    UserEntity,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.mappers import (
    FincaPersistenceMapper,
    UserPersistenceMapper,
)

_run = asyncio.run
_UID = "550e8400-e29b-41d4-a716-446655440000"
_FID = "660e8400-e29b-41d4-a716-446655440000"
_HASH = "digest::placeholder-hash-value"


@pytest.mark.parametrize("sslmode", ["require", "verify-ca", "verify-full"])
def test_prepare_async_database_config_neon_ssl_modes(sslmode: str) -> None:
    """Los modos SSL seguros limpian la query de asyncpg y configuran SSLContext."""
    raw_url = (
        "postgresql+asyncpg://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb"
        f"?sslmode={sslmode}&channel_binding=require&application_name=fincas_api"
    )

    clean_url, connect_args = prepare_async_database_config(raw_url)

    expected_url = (
        "postgresql+asyncpg://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb"
        "?application_name=fincas_api"
    )
    assert clean_url == expected_url
    assert "sslmode" not in clean_url
    assert "channel_binding" not in clean_url
    assert isinstance(connect_args["ssl"], ssl.SSLContext)


def test_prepare_async_database_config_neon_only_ssl_params() -> None:
    """Una URL Neon con sslmode y channel_binding queda sin cadena de consulta."""
    raw_url = (
        "postgresql+asyncpg://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )

    clean_url, connect_args = prepare_async_database_config(raw_url)

    assert clean_url == "postgresql+asyncpg://user:pass@ep-cool-rain.us-east-2.aws.neon.tech/neondb"
    assert isinstance(connect_args["ssl"], ssl.SSLContext)


def test_prepare_async_database_config_disable_and_sqlite() -> None:
    """sslmode=disable desactiva SSL y SQLite mantiene su URL sin argumentos extra."""
    pg_url = "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db?sslmode=disable"
    clean_pg_url, pg_connect_args = prepare_async_database_config(pg_url)

    assert clean_pg_url == "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db"
    assert pg_connect_args == {"ssl": False}

    sqlite_url = "sqlite+aiosqlite:///:memory:"
    clean_sqlite_url, sqlite_connect_args = prepare_async_database_config(sqlite_url)

    assert clean_sqlite_url == sqlite_url
    assert sqlite_connect_args == {}


def test_prepare_async_database_config_rejects_blank_url() -> None:
    """Una URL de base de datos vacía debe lanzar ValueError."""
    with pytest.raises(ValueError):
        prepare_async_database_config("   ")


def test_create_db_engine_configures_pool_pre_ping_for_postgres() -> None:
    """El motor PostgreSQL habilita pool_pre_ping y el de SQLite opera en memoria."""
    pg_engine = create_db_engine(
        "postgresql+asyncpg://postgres:postgres@localhost:5432/fincas_db?sslmode=require"
    )
    sqlite_engine = create_db_engine("sqlite+aiosqlite:///:memory:")

    async def _dispose() -> None:
        await pg_engine.dispose()
        await sqlite_engine.dispose()

    try:
        assert pg_engine.pool._pre_ping is True
        assert sqlite_engine.dialect.name == "sqlite"
    finally:
        _run(_dispose())


def test_init_schema_and_session_factory_persist_entities_in_sqlite() -> None:
    """init_schema crea users y fincas en SQLite y permite persistir entidades vía ORM."""

    async def _exercise() -> None:
        engine = create_db_engine("sqlite+aiosqlite:///:memory:")
        try:
            await init_schema(engine)
            await init_schema(engine)

            async with engine.connect() as conn:
                tables = await conn.run_sync(lambda sync_c: set(inspect(sync_c).get_table_names()))
                user_indexes = await conn.run_sync(
                    lambda sync_c: {idx["name"] for idx in inspect(sync_c).get_indexes("users")}
                )
                finca_indexes = await conn.run_sync(
                    lambda sync_c: {idx["name"] for idx in inspect(sync_c).get_indexes("fincas")}
                )

            assert {"users", "fincas"}.issubset(tables)
            assert {"idx_users_role", "ix_users_email"}.issubset(user_indexes)
            assert {"idx_fincas_ciudad", "idx_fincas_departamento"}.issubset(finca_indexes)

            session_factory = create_session_factory(engine)
            assert session_factory.kw["expire_on_commit"] is False

            user = UserModel.create(
                user_id=UserId(_UID),
                name=UserName("Ana Gómez"),
                email=UserEmail("ANA@EJEMPLO.CO"),
                password=HashedPassword(_HASH),
                role=UserRole.ADMIN,
                status=UserStatus.ACTIVE,
            )
            finca = FincaModel.create(
                finca_id=FincaId(_FID),
                nombre=FincaNombre("Hacienda El Sol"),
                superficie=FincaSuperficie.from_hectareas(Decimal("12.50")),
                personal=FincaPersonal(propietario="Carlos Ruiz", capataz="Pedro Díaz"),
                ubicacion=FincaUbicacion(pais=None, departamento="Bolívar", ciudad="Cartagena"),
                produccion=FincaProduccion(produce_leche=True, produce_frutas=True),
            )

            async with session_factory() as session:
                session.add(
                    UserPersistenceMapper.to_entity(
                        UserPersistenceMapper.to_persistence_request(user)
                    )
                )
                session.add(
                    FincaPersistenceMapper.to_entity(
                        FincaPersistenceMapper.to_persistence_request(finca)
                    )
                )
                await session.commit()

            async with session_factory() as session:
                stored_user = (
                    await session.execute(select(UserEntity).where(UserEntity.id == _UID))
                ).scalar_one()
                stored_finca = (
                    await session.execute(select(FincaEntity).where(FincaEntity.id == _FID))
                ).scalar_one()

            restored_user = UserPersistenceMapper.to_domain(
                UserPersistenceMapper.to_persistence_response(stored_user)
            )
            restored_finca = FincaPersistenceMapper.to_domain(
                FincaPersistenceMapper.to_persistence_response(stored_finca)
            )

            assert restored_user.id == user.id
            assert restored_user.email == user.email
            assert restored_user.password == user.password
            assert restored_user.created_at is not None
            assert restored_user.updated_at is not None

            assert restored_finca.id == finca.id
            assert restored_finca.superficie == finca.superficie
            assert restored_finca.ubicacion.pais == "Colombia"
            assert restored_finca.created_at is not None
            assert restored_finca.updated_at is not None
        finally:
            await engine.dispose()

    _run(_exercise())


def test_user_persistence_mapper_roundtrip_update_and_secret_masking() -> None:
    """UserPersistenceMapper realiza ida y vuelta completa y oculta el secreto en repr."""
    domain_user = UserModel.create(
        user_id=UserId(_UID),
        name=UserName("Luis Pérez"),
        email=UserEmail("luis@ejemplo.co"),
        password=HashedPassword(_HASH),
        role=UserRole.REVIEWER,
        status=UserStatus.PENDING,
    )

    request = UserPersistenceMapper.to_persistence_request(domain_user)
    assert isinstance(request, UserPersistenceRequest)
    assert _HASH not in repr(request)

    entity = UserPersistenceMapper.to_entity(request)
    ts = datetime(2026, 5, 10, 12, 0, tzinfo=UTC)
    entity.created_at = ts
    entity.updated_at = ts

    response = UserPersistenceMapper.to_persistence_response(entity)
    assert isinstance(response, UserPersistenceResponse)
    assert _HASH not in repr(response)

    restored = UserPersistenceMapper.to_domain(response)
    assert restored.id == domain_user.id
    assert restored.name == domain_user.name
    assert restored.email == domain_user.email
    assert restored.password == domain_user.password
    assert restored.role == domain_user.role
    assert restored.status == domain_user.status
    assert restored.created_at == ts
    assert restored.updated_at == ts

    updated_model = domain_user.activate().update_profile(
        name=UserName("Luis Actualizado"),
        email=UserEmail("luis.nuevo@ejemplo.co"),
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
        password=HashedPassword("digest::new-hash-value"),
    )
    updated_request = UserPersistenceMapper.to_persistence_request(updated_model)
    returned_entity = UserPersistenceMapper.apply_to_entity(entity, updated_request)

    assert returned_entity is entity
    assert entity.id == _UID
    assert entity.name == "Luis Actualizado"
    assert entity.email == "luis.nuevo@ejemplo.co"
    assert entity.role == "ADMIN"
    assert entity.status == "ACTIVE"
    assert entity.password == "digest::new-hash-value"


def test_finca_persistence_mapper_roundtrip_and_update() -> None:
    """FincaPersistenceMapper realiza ida y vuelta completa preservando precisión decimal."""
    domain_finca = FincaModel.create(
        finca_id=FincaId(_FID),
        nombre=FincaNombre("Finca La Esperanza"),
        superficie=FincaSuperficie.from_hectareas(Decimal("25.75")),
        personal=FincaPersonal(propietario="Marta Suárez", capataz="Jorge Blanco"),
        ubicacion=FincaUbicacion(pais="Colombia", departamento="Antioquia", ciudad="Rionegro"),
        produccion=FincaProduccion(produce_cereales=True, produce_verduras=True),
    )

    request = FincaPersistenceMapper.to_persistence_request(domain_finca)
    assert isinstance(request, FincaPersistenceRequest)

    entity = FincaPersistenceMapper.to_entity(request)
    ts = datetime(2026, 5, 10, 14, 30, tzinfo=UTC)
    entity.created_at = ts
    entity.updated_at = ts

    response = FincaPersistenceMapper.to_persistence_response(entity)
    assert isinstance(response, FincaPersistenceResponse)

    restored = FincaPersistenceMapper.to_domain(response)
    assert restored.id == domain_finca.id
    assert restored.nombre == domain_finca.nombre
    assert restored.superficie == domain_finca.superficie
    assert restored.personal == domain_finca.personal
    assert restored.ubicacion == domain_finca.ubicacion
    assert restored.produccion == domain_finca.produccion
    assert restored.created_at == ts
    assert restored.updated_at == ts

    updated_model = domain_finca.update(
        nombre=FincaNombre("Finca Renovada"),
        superficie=FincaSuperficie.from_hectareas(Decimal("30.00")),
        personal=FincaPersonal(propietario="Marta Suárez", capataz="Lucía Mora"),
        ubicacion=FincaUbicacion(pais="Colombia", departamento="Antioquia", ciudad="Marinilla"),
        produccion=FincaProduccion(produce_leche=True),
    )
    updated_request = FincaPersistenceMapper.to_persistence_request(updated_model)
    returned_entity = FincaPersistenceMapper.apply_to_entity(entity, updated_request)

    assert returned_entity is entity
    assert entity.id == _FID
    assert entity.nombre == "Finca Renovada"
    assert entity.num_hectareas == Decimal("30.00")
    assert entity.metros_cuadrados == Decimal("300000.00")
    assert entity.ciudad == "Marinilla"
    assert entity.produce_leche is True
    assert entity.produce_cereales is False


def test_persistence_mappers_enforce_domain_invariants_on_to_domain() -> None:
    """to_domain delega en from_primitives y rechaza datos corruptos de persistencia."""
    invalid_user_response = UserPersistenceResponse(
        id=_UID,
        name="Ana",
        email="ana@ejemplo.co",
        password=_HASH,
        role="INVALID_ROLE",
        status="ACTIVE",
    )
    with pytest.raises(InvalidUserRoleException):
        UserPersistenceMapper.to_domain(invalid_user_response)

    invalid_finca_response = FincaPersistenceResponse(
        id=_FID,
        nombre="Finca Norte",
        num_hectareas=Decimal("-5.00"),
        metros_cuadrados=Decimal("100.00"),
        propietario="Carlos",
        capataz="Pedro",
        pais="Colombia",
        departamento="Bolívar",
        ciudad="Cartagena",
        produce_leche=False,
        produce_cereales=False,
        produce_frutas=False,
        produce_verduras=False,
    )
    with pytest.raises(InvalidFincaDataException):
        FincaPersistenceMapper.to_domain(invalid_finca_response)
