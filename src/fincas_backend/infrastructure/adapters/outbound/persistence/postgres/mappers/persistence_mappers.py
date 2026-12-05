"""Mapeadores de persistencia entre modelos de dominio, DTOs y entidades ORM."""

from decimal import Decimal

from fincas_backend.domain.models import FincaModel, UserModel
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


class UserPersistenceMapper:
    """Convierte modelos de usuario entre dominio, DTOs de persistencia y ORM."""

    @staticmethod
    def to_persistence_request(model: UserModel) -> UserPersistenceRequest:
        """Transformar un modelo de dominio de usuario en un DTO de escritura."""
        return UserPersistenceRequest(
            id=model.id.value,
            name=model.name.value,
            email=model.email.value,
            password=model.password.value,
            role=model.role.value,
            status=model.status.value,
        )

    @staticmethod
    def to_entity(request: UserPersistenceRequest) -> UserEntity:
        """Construir una entidad ORM de usuario a partir del DTO de solicitud."""
        return UserEntity(
            id=request.id,
            name=request.name,
            email=request.email,
            password=request.password,
            role=request.role,
            status=request.status,
        )

    @staticmethod
    def apply_to_entity(entity: UserEntity, request: UserPersistenceRequest) -> UserEntity:
        """Actualizar los campos mutables de una entidad de usuario existente."""
        entity.name = request.name
        entity.email = request.email
        entity.password = request.password
        entity.role = request.role
        entity.status = request.status
        return entity

    @staticmethod
    def to_persistence_response(entity: UserEntity) -> UserPersistenceResponse:
        """Transformar una entidad ORM de usuario en un DTO de lectura."""
        return UserPersistenceResponse(
            id=entity.id,
            name=entity.name,
            email=entity.email,
            password=entity.password,
            role=entity.role,
            status=entity.status,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def to_domain(response: UserPersistenceResponse) -> UserModel:
        """Reconstruir el modelo de dominio validando invariantes desde valores primitivos."""
        return UserModel.from_primitives(
            user_id=response.id,
            name=response.name,
            email=response.email,
            password_hash=response.password,
            role=response.role,
            status=response.status,
            created_at=response.created_at,
            updated_at=response.updated_at,
        )


class FincaPersistenceMapper:
    """Convierte modelos de finca entre dominio, DTOs de persistencia y ORM."""

    @staticmethod
    def to_persistence_request(model: FincaModel) -> FincaPersistenceRequest:
        """Transformar un modelo de dominio de finca en un DTO de escritura."""
        return FincaPersistenceRequest(
            id=model.id.value,
            nombre=model.nombre.value,
            num_hectareas=model.superficie.num_hectareas,
            metros_cuadrados=model.superficie.metros_cuadrados,  # type: ignore[arg-type]
            propietario=model.personal.propietario,
            capataz=model.personal.capataz,
            pais=model.ubicacion.pais,  # type: ignore[arg-type]
            departamento=model.ubicacion.departamento,
            ciudad=model.ubicacion.ciudad,
            produce_leche=model.produccion.produce_leche,
            produce_cereales=model.produccion.produce_cereales,
            produce_frutas=model.produccion.produce_frutas,
            produce_verduras=model.produccion.produce_verduras,
        )

    @staticmethod
    def to_entity(request: FincaPersistenceRequest) -> FincaEntity:
        """Construir una entidad ORM de finca a partir del DTO de solicitud."""
        return FincaEntity(
            id=request.id,
            nombre=request.nombre,
            num_hectareas=request.num_hectareas,
            metros_cuadrados=request.metros_cuadrados,
            propietario=request.propietario,
            capataz=request.capataz,
            pais=request.pais,
            departamento=request.departamento,
            ciudad=request.ciudad,
            produce_leche=request.produce_leche,
            produce_cereales=request.produce_cereales,
            produce_frutas=request.produce_frutas,
            produce_verduras=request.produce_verduras,
        )

    @staticmethod
    def apply_to_entity(entity: FincaEntity, request: FincaPersistenceRequest) -> FincaEntity:
        """Actualizar los campos mutables de una entidad de finca existente."""
        entity.nombre = request.nombre
        entity.num_hectareas = request.num_hectareas
        entity.metros_cuadrados = request.metros_cuadrados
        entity.propietario = request.propietario
        entity.capataz = request.capataz
        entity.pais = request.pais
        entity.departamento = request.departamento
        entity.ciudad = request.ciudad
        entity.produce_leche = request.produce_leche
        entity.produce_cereales = request.produce_cereales
        entity.produce_frutas = request.produce_frutas
        entity.produce_verduras = request.produce_verduras
        return entity

    @staticmethod
    def to_persistence_response(entity: FincaEntity) -> FincaPersistenceResponse:
        """Transformar una entidad ORM de finca en un DTO de lectura."""
        num_hectareas = (
            entity.num_hectareas
            if isinstance(entity.num_hectareas, Decimal)
            else Decimal(str(entity.num_hectareas))
        )
        metros_cuadrados = (
            entity.metros_cuadrados
            if isinstance(entity.metros_cuadrados, Decimal)
            else Decimal(str(entity.metros_cuadrados))
        )
        return FincaPersistenceResponse(
            id=entity.id,
            nombre=entity.nombre,
            num_hectareas=num_hectareas,
            metros_cuadrados=metros_cuadrados,
            propietario=entity.propietario,
            capataz=entity.capataz,
            pais=entity.pais,
            departamento=entity.departamento,
            ciudad=entity.ciudad,
            produce_leche=bool(entity.produce_leche),
            produce_cereales=bool(entity.produce_cereales),
            produce_frutas=bool(entity.produce_frutas),
            produce_verduras=bool(entity.produce_verduras),
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def to_domain(response: FincaPersistenceResponse) -> FincaModel:
        """Reconstruir el modelo de dominio validando invariantes desde valores primitivos."""
        return FincaModel.from_primitives(
            finca_id=response.id,
            nombre=response.nombre,
            num_hectareas=response.num_hectareas,
            metros_cuadrados=response.metros_cuadrados,
            propietario=response.propietario,
            capataz=response.capataz,
            pais=response.pais,
            departamento=response.departamento,
            ciudad=response.ciudad,
            produce_leche=response.produce_leche,
            produce_cereales=response.produce_cereales,
            produce_frutas=response.produce_frutas,
            produce_verduras=response.produce_verduras,
            created_at=response.created_at,
            updated_at=response.updated_at,
        )
