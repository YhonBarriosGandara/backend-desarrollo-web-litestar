"""Pruebas de integración asíncronas para los adaptadores de repositorio PostgreSQL."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincas_backend.domain.enums import UserRole, UserStatus
from fincas_backend.domain.exceptions import (
    FincaAlreadyExistsException,
    FincaNotFoundException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from fincas_backend.domain.models import FincaModel, UserModel
from fincas_backend.domain.ports.outbound import FincaRepositoryPort, UserRepositoryPort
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
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.adapters import (
    PostgresFincaAdapter,
    PostgresUserAdapter,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.config import (
    create_db_engine,
    create_session_factory,
    init_schema,
)
from fincas_backend.infrastructure.adapters.outbound.persistence.postgres.entities import UserEntity

_UID_1 = "550e8400-e29b-41d4-a716-446655440001"
_UID_2 = "550e8400-e29b-41d4-a716-446655440002"
_UID_3 = "550e8400-e29b-41d4-a716-446655440003"
_UID_MISSING = "550e8400-e29b-41d4-a716-446655440099"

_FID_1 = "660e8400-e29b-41d4-a716-446655440001"
_FID_2 = "660e8400-e29b-41d4-a716-446655440002"
_FID_3 = "660e8400-e29b-41d4-a716-446655440003"
_FID_MISSING = "660e8400-e29b-41d4-a716-446655440099"

_HASH_INITIAL = "hash::placeholder-digest-initial"
_HASH_UPDATED = "hash::placeholder-digest-updated"


def _run_with_repos(
    operation: Callable[
        [PostgresUserAdapter, PostgresFincaAdapter, async_sessionmaker[AsyncSession]],
        Awaitable[None],
    ],
) -> None:
    """Ejecutar una prueba sobre SQLite asíncrono en memoria con esquema inicializado."""

    async def _runner() -> None:
        engine = create_db_engine("sqlite+aiosqlite:///:memory:")
        try:
            await init_schema(engine)
            session_factory = create_session_factory(engine)
            await operation(
                PostgresUserAdapter(session_factory),
                PostgresFincaAdapter(session_factory),
                session_factory,
            )
        finally:
            await engine.dispose()

    asyncio.run(_runner())


def _build_user(
    *,
    user_id: str = _UID_1,
    name: str = "Ana Gómez",
    email: str = "ana@ejemplo.co",
    password_hash: str = _HASH_INITIAL,
    role: UserRole = UserRole.MEMBER,
    status: UserStatus = UserStatus.ACTIVE,
) -> UserModel:
    """Construir un modelo de dominio de usuario válido para pruebas."""
    return UserModel.create(
        user_id=UserId(user_id),
        name=UserName(name),
        email=UserEmail(email),
        password=HashedPassword(password_hash),
        role=role,
        status=status,
    )


def _build_finca(
    *,
    finca_id: str = _FID_1,
    nombre: str = "Hacienda El Sol",
    hectareas: str = "12.34",
    pais: str | None = None,
    produce_leche: bool = True,
    produce_cereales: bool = False,
    produce_frutas: bool = True,
    produce_verduras: bool = False,
) -> FincaModel:
    """Construir un modelo de dominio de finca válido para pruebas."""
    return FincaModel.create(
        finca_id=FincaId(finca_id),
        nombre=FincaNombre(nombre),
        superficie=FincaSuperficie.from_hectareas(Decimal(hectareas)),
        personal=FincaPersonal(propietario="Carlos Ruiz", capataz="Pedro Díaz"),
        ubicacion=FincaUbicacion(pais=pais, departamento="Bolívar", ciudad="Cartagena"),
        produccion=FincaProduccion(
            produce_leche=produce_leche,
            produce_cereales=produce_cereales,
            produce_frutas=produce_frutas,
            produce_verduras=produce_verduras,
        ),
    )


def test_postgres_adapters_conform_to_repository_ports() -> None:
    """Los adaptadores PostgreSQL implementan estructuralmente sus puertos de dominio."""

    async def _exercise(
        user_repo: PostgresUserAdapter,
        finca_repo: PostgresFincaAdapter,
        _: async_sessionmaker[AsyncSession],
    ) -> None:
        assert isinstance(user_repo, UserRepositoryPort)
        assert isinstance(finca_repo, FincaRepositoryPort)

    _run_with_repos(_exercise)


def test_user_adapter_crud_lookup_and_ordering() -> None:
    """PostgresUserAdapter ejecuta CRUDL completo, búsquedas por correo y ordenación."""

    async def _exercise(
        user_repo: PostgresUserAdapter,
        _: PostgresFincaAdapter,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        user_zoe = _build_user(user_id=_UID_1, name="Zoe Ríos", email="ZOE@EJEMPLO.CO")
        user_carlos = _build_user(user_id=_UID_2, name="Carlos Mora", email="carlos@ejemplo.co")
        user_ana = _build_user(user_id=_UID_3, name="Ana Pérez", email="ana@ejemplo.co")

        saved_zoe = await user_repo.save(user_zoe)
        await user_repo.save(user_carlos)
        await user_repo.save(user_ana)

        assert saved_zoe.id == user_zoe.id
        assert saved_zoe.email.value == "zoe@ejemplo.co"
        assert saved_zoe.created_at is not None
        assert saved_zoe.updated_at is not None

        # Alinear created_at para comprobar desempate alfabético por nombre tras orden cronológico.
        t_earlier = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
        t_tie = t_earlier + timedelta(minutes=5)
        async with session_factory() as session:
            await session.execute(
                update(UserEntity).where(UserEntity.id == _UID_1).values(created_at=t_earlier)
            )
            await session.execute(
                update(UserEntity)
                .where(UserEntity.id.in_((_UID_2, _UID_3)))
                .values(created_at=t_tie)
            )
            await session.commit()

        by_id = await user_repo.get_by_id(UserId(_UID_1))
        assert by_id is not None
        assert by_id.name.value == "Zoe Ríos"
        assert await user_repo.get_by_id(UserId(_UID_MISSING)) is None

        by_email = await user_repo.get_by_email(UserEmail("  ZOE@EJEMPLO.CO  "))
        assert by_email is not None
        assert by_email.id == UserId(_UID_1)
        assert await user_repo.get_by_email(UserEmail("nadie@ejemplo.co")) is None

        listed = await user_repo.list_all()
        assert [u.name.value for u in listed] == ["Zoe Ríos", "Ana Pérez", "Carlos Mora"]

        updated_model = by_id.update_profile(
            name=UserName("Zoe Actualizada"),
            email=UserEmail("zoe.nueva@ejemplo.co"),
            role=UserRole.ADMIN,
            status=UserStatus.BLOCKED,
            password=HashedPassword(_HASH_UPDATED),
        )
        updated = await user_repo.update(updated_model)
        assert updated.name.value == "Zoe Actualizada"
        assert updated.email.value == "zoe.nueva@ejemplo.co"
        assert updated.role == UserRole.ADMIN
        assert updated.status == UserStatus.BLOCKED
        assert updated.password.value == _HASH_UPDATED

        assert await user_repo.get_by_email(UserEmail("zoe@ejemplo.co")) is None
        assert await user_repo.get_by_email(UserEmail("zoe.nueva@ejemplo.co")) is not None

        assert await user_repo.delete(UserId(_UID_1)) is True
        assert await user_repo.get_by_id(UserId(_UID_1)) is None
        assert await user_repo.delete(UserId(_UID_1)) is False
        assert await user_repo.delete(UserId(_UID_MISSING)) is False

    _run_with_repos(_exercise)


def test_user_adapter_conflict_and_missing_errors() -> None:
    """PostgresUserAdapter traduce correos duplicados y ausencias en excepciones de dominio."""

    async def _exercise(
        user_repo: PostgresUserAdapter,
        _: PostgresFincaAdapter,
        __: async_sessionmaker[AsyncSession],
    ) -> None:
        user_one = await user_repo.save(_build_user(user_id=_UID_1, email="ana@ejemplo.co"))
        await user_repo.save(_build_user(user_id=_UID_2, name="Luis", email="luis@ejemplo.co"))

        duplicate_email_user = _build_user(user_id=_UID_3, name="Otra", email="ANA@EJEMPLO.CO")
        with pytest.raises(UserAlreadyExistsException):
            await user_repo.save(duplicate_email_user)

        missing_user = _build_user(user_id=_UID_MISSING, email="missing@ejemplo.co")
        with pytest.raises(UserNotFoundException):
            await user_repo.update(missing_user)

        conflicting_update = user_one.update_profile(
            name=UserName("Ana Conflicto"),
            email=UserEmail("luis@ejemplo.co"),
            role=user_one.role,
            status=user_one.status,
        )
        with pytest.raises(UserAlreadyExistsException):
            await user_repo.update(conflicting_update)

        persisted = await user_repo.get_by_id(UserId(_UID_1))
        assert persisted is not None
        assert persisted.email.value == "ana@ejemplo.co"
        assert persisted.name.value == "Ana Gómez"

    _run_with_repos(_exercise)


def test_finca_adapter_crud_precision_flags_and_ordering() -> None:
    """PostgresFincaAdapter preserva Decimal, país por defecto, banderas y orden alfabético."""

    async def _exercise(
        _: PostgresUserAdapter,
        finca_repo: PostgresFincaAdapter,
        __: async_sessionmaker[AsyncSession],
    ) -> None:
        finca_villa = _build_finca(
            finca_id=_FID_1,
            nombre="Villa Clara",
            hectareas="12.34",
            pais=None,
            produce_leche=True,
            produce_cereales=False,
            produce_frutas=True,
            produce_verduras=False,
        )
        finca_bosque = _build_finca(finca_id=_FID_2, nombre="Bosque Verde", hectareas="5.50")
        finca_altamira = _build_finca(finca_id=_FID_3, nombre="Altamira", hectareas="8.00")

        saved_villa = await finca_repo.save(finca_villa)
        await finca_repo.save(finca_bosque)
        await finca_repo.save(finca_altamira)

        assert isinstance(saved_villa.superficie.num_hectareas, Decimal)
        assert isinstance(saved_villa.superficie.metros_cuadrados, Decimal)
        assert saved_villa.superficie.num_hectareas == Decimal("12.34")
        assert saved_villa.superficie.metros_cuadrados == Decimal("123400.00")
        assert saved_villa.ubicacion.pais == "Colombia"
        assert saved_villa.produccion.produce_leche is True
        assert saved_villa.produccion.produce_cereales is False
        assert saved_villa.produccion.produce_frutas is True
        assert saved_villa.produccion.produce_verduras is False
        assert saved_villa.created_at is not None
        assert saved_villa.updated_at is not None

        fetched = await finca_repo.get_by_id(FincaId(_FID_1))
        assert fetched is not None
        assert fetched.superficie.num_hectareas == Decimal("12.34")
        assert fetched.superficie.metros_cuadrados == Decimal("123400.00")
        assert fetched.ubicacion.pais == "Colombia"
        assert await finca_repo.get_by_id(FincaId(_FID_MISSING)) is None

        listed = await finca_repo.list_all()
        assert [f.nombre.value for f in listed] == ["Altamira", "Bosque Verde", "Villa Clara"]

        updated_model = fetched.update(
            nombre=FincaNombre("Villa Renovada"),
            superficie=FincaSuperficie.from_hectareas(Decimal("25.75")),
            personal=FincaPersonal(propietario="Marta Suárez", capataz="Lucía Mora"),
            ubicacion=FincaUbicacion(pais="Colombia", departamento="Antioquia", ciudad="Rionegro"),
            produccion=FincaProduccion(
                produce_leche=False,
                produce_cereales=True,
                produce_frutas=False,
                produce_verduras=True,
            ),
        )
        updated = await finca_repo.update(updated_model)
        assert updated.nombre.value == "Villa Renovada"
        assert updated.superficie.num_hectareas == Decimal("25.75")
        assert updated.superficie.metros_cuadrados == Decimal("257500.00")
        assert updated.ubicacion.ciudad == "Rionegro"
        assert updated.produccion.produce_leche is False
        assert updated.produccion.produce_cereales is True
        assert updated.produccion.produce_frutas is False
        assert updated.produccion.produce_verduras is True

        reloaded = await finca_repo.get_by_id(FincaId(_FID_1))
        assert reloaded is not None
        assert reloaded.superficie.metros_cuadrados == Decimal("257500.00")
        assert reloaded.produccion.produce_verduras is True

        assert await finca_repo.delete(FincaId(_FID_1)) is True
        assert await finca_repo.get_by_id(FincaId(_FID_1)) is None
        assert await finca_repo.delete(FincaId(_FID_1)) is False
        assert await finca_repo.delete(FincaId(_FID_MISSING)) is False

    _run_with_repos(_exercise)


def test_finca_adapter_conflict_and_missing_errors() -> None:
    """PostgresFincaAdapter traduce colisiones de identificador y fincas inexistentes."""

    async def _exercise(
        _: PostgresUserAdapter,
        finca_repo: PostgresFincaAdapter,
        __: async_sessionmaker[AsyncSession],
    ) -> None:
        await finca_repo.save(_build_finca(finca_id=_FID_1, nombre="La Pradera"))

        with pytest.raises(FincaAlreadyExistsException):
            await finca_repo.save(_build_finca(finca_id=_FID_1, nombre="Otra Finca"))

        with pytest.raises(FincaNotFoundException):
            await finca_repo.update(_build_finca(finca_id=_FID_MISSING, nombre="Inexistente"))

        persisted = await finca_repo.get_by_id(FincaId(_FID_1))
        assert persisted is not None
        assert persisted.nombre.value == "La Pradera"

    _run_with_repos(_exercise)
