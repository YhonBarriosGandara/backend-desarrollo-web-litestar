"""Adaptadores de repositorio PostgreSQL con SQLAlchemy asíncrono para usuarios y fincas."""

from collections.abc import Callable
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.sql.elements import ColumnElement

from fincas_backend.domain.exceptions import (
    DomainException,
    FincaAlreadyExistsException,
    FincaNotFoundException,
    UserAlreadyExistsException,
    UserNotFoundException,
)
from fincas_backend.domain.models import FincaModel, UserModel
from fincas_backend.domain.value_objects import FincaId, UserEmail, UserId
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


class _PersistenceMapper[ModelT, EntityT, RequestT, ResponseT](Protocol):
    """Contrato estructural de mapeo entre modelo de dominio, DTO y entidad ORM."""

    @staticmethod
    def to_persistence_request(model: ModelT) -> RequestT:
        """Transformar un modelo de dominio en DTO de escritura."""
        ...

    @staticmethod
    def to_entity(request: RequestT) -> EntityT:
        """Construir una entidad ORM a partir del DTO de escritura."""
        ...

    @staticmethod
    def apply_to_entity(entity: EntityT, request: RequestT) -> EntityT:
        """Aplicar los campos mutables del DTO de escritura a la entidad ORM."""
        ...

    @staticmethod
    def to_persistence_response(entity: EntityT) -> ResponseT:
        """Transformar una entidad ORM en DTO de lectura."""
        ...

    @staticmethod
    def to_domain(response: ResponseT) -> ModelT:
        """Reconstruir el modelo de dominio desde el DTO de lectura."""
        ...


async def _commit_session(
    session: AsyncSession,
    *,
    on_integrity_error: Callable[[], DomainException] | None = None,
) -> None:
    """Confirmar la transacción y traducir conflictos de integridad cuando corresponda."""
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if on_integrity_error is not None:
            raise on_integrity_error() from exc
        raise


class _PostgresRepositoryBase[ModelT, EntityT, RequestT, ResponseT]:
    """Base común para adaptadores de repositorio SQLAlchemy asíncronos."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        entity_cls: type[EntityT],
        mapper: _PersistenceMapper[ModelT, EntityT, RequestT, ResponseT],
    ) -> None:
        """Inicializar la fábrica de sesiones, la clase ORM y el mapeador asociado."""
        self._session_factory = session_factory
        self._entity_cls = entity_cls
        self._mapper = mapper

    def _to_domain(self, entity: EntityT) -> ModelT:
        """Reconstruir el modelo de dominio a partir de una entidad ORM."""
        return self._mapper.to_domain(self._mapper.to_persistence_response(entity))

    async def _save_model(
        self,
        model: ModelT,
        *,
        on_integrity_error: Callable[[], DomainException],
    ) -> ModelT:
        """Persistir una entidad nueva y traducir errores de integridad tras revertir."""
        entity = self._mapper.to_entity(self._mapper.to_persistence_request(model))
        async with self._session_factory() as session:
            session.add(entity)
            await _commit_session(session, on_integrity_error=on_integrity_error)
            return self._to_domain(entity)

    async def _update_model(
        self,
        entity_id: str,
        model: ModelT,
        *,
        on_not_found: Callable[[], DomainException],
        on_integrity_error: Callable[[], DomainException] | None = None,
    ) -> ModelT:
        """Actualizar una entidad existente por clave primaria o lanzar error de dominio."""
        request = self._mapper.to_persistence_request(model)
        async with self._session_factory() as session:
            entity = await session.get(self._entity_cls, entity_id)
            if entity is None:
                raise on_not_found()
            self._mapper.apply_to_entity(entity, request)
            await _commit_session(session, on_integrity_error=on_integrity_error)
            return self._to_domain(entity)

    async def _get_model_by_id(self, entity_id: str) -> ModelT | None:
        """Obtener un modelo de dominio por clave primaria o devolver None si no existe."""
        async with self._session_factory() as session:
            entity = await session.get(self._entity_cls, entity_id)
            return None if entity is None else self._to_domain(entity)

    async def _list_models(self, *order_by: ColumnElement[Any]) -> list[ModelT]:
        """Listar todas las entidades ordenadas según los criterios especificados."""
        async with self._session_factory() as session:
            stmt = select(self._entity_cls).order_by(*order_by)
            entities = (await session.execute(stmt)).scalars().all()
            return [self._to_domain(entity) for entity in entities]

    async def _delete_model_by_id(self, entity_id: str) -> bool:
        """Eliminar una entidad por clave primaria e indicar si fue localizada."""
        async with self._session_factory() as session:
            entity = await session.get(self._entity_cls, entity_id)
            if entity is None:
                return False
            await session.delete(entity)
            await session.commit()
            return True


class PostgresUserAdapter(
    _PostgresRepositoryBase[UserModel, UserEntity, UserPersistenceRequest, UserPersistenceResponse]
):
    """Adaptador de persistencia PostgreSQL para el puerto de repositorio de usuarios."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """Inicializar el adaptador de usuarios con su fábrica de sesiones."""
        super().__init__(session_factory, entity_cls=UserEntity, mapper=UserPersistenceMapper)

    async def save(self, user: UserModel) -> UserModel:
        """Persistir un usuario nuevo y traducir conflictos por correo duplicado."""
        return await self._save_model(
            user,
            on_integrity_error=lambda: UserAlreadyExistsException.because_email_exists(
                user.email.value
            ),
        )

    async def update(self, user: UserModel) -> UserModel:
        """Actualizar un usuario existente validando existencia y unicidad del correo."""
        return await self._update_model(
            user.id.value,
            user,
            on_not_found=lambda: UserNotFoundException.because_id_not_found(user.id.value),
            on_integrity_error=lambda: UserAlreadyExistsException.because_email_exists(
                user.email.value
            ),
        )

    async def get_by_id(self, user_id: UserId) -> UserModel | None:
        """Consultar un usuario por su identificador o devolver None si no existe."""
        return await self._get_model_by_id(user_id.value)

    async def get_by_email(self, email: UserEmail) -> UserModel | None:
        """Consultar un usuario por su correo electrónico normalizado o devolver None."""
        async with self._session_factory() as session:
            stmt = select(UserEntity).where(UserEntity.email == email.value)
            entity = (await session.execute(stmt)).scalar_one_or_none()
            return None if entity is None else self._to_domain(entity)

    async def list_all(self) -> list[UserModel]:
        """Listar todos los usuarios ordenados por fecha de creación y nombre."""
        return await self._list_models(UserEntity.created_at.asc(), UserEntity.name.asc())

    async def delete(self, user_id: UserId) -> bool:
        """Eliminar un usuario por su identificador e indicar si existía."""
        return await self._delete_model_by_id(user_id.value)


class PostgresFincaAdapter(
    _PostgresRepositoryBase[
        FincaModel, FincaEntity, FincaPersistenceRequest, FincaPersistenceResponse
    ]
):
    """Adaptador de persistencia PostgreSQL para el puerto de repositorio de fincas."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        """Inicializar el adaptador de fincas con su fábrica de sesiones."""
        super().__init__(session_factory, entity_cls=FincaEntity, mapper=FincaPersistenceMapper)

    async def save(self, finca: FincaModel) -> FincaModel:
        """Persistir una finca nueva y traducir colisiones por identificador duplicado."""
        return await self._save_model(
            finca,
            on_integrity_error=lambda: FincaAlreadyExistsException.because_id_exists(
                finca.id.value
            ),
        )

    async def update(self, finca: FincaModel) -> FincaModel:
        """Actualizar una finca existente o lanzar excepción si no se encuentra."""
        return await self._update_model(
            finca.id.value,
            finca,
            on_not_found=lambda: FincaNotFoundException.because_id_not_found(finca.id.value),
        )

    async def get_by_id(self, finca_id: FincaId) -> FincaModel | None:
        """Consultar una finca por su identificador o devolver None si no existe."""
        return await self._get_model_by_id(finca_id.value)

    async def list_all(self) -> list[FincaModel]:
        """Listar todas las fincas ordenadas alfabéticamente por nombre."""
        return await self._list_models(FincaEntity.nombre.asc())

    async def delete(self, finca_id: FincaId) -> bool:
        """Eliminar una finca por su identificador e indicar si existía."""
        return await self._delete_model_by_id(finca_id.value)
