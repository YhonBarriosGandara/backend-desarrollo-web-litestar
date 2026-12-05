"""Mapeador entre DTOs de aplicación y el modelo de dominio de fincas."""

from fincas_backend.application.dto.command import CreateFincaCommand, UpdateFincaCommand
from fincas_backend.application.dto.request import CreateFincaRequest, UpdateFincaRequest
from fincas_backend.application.dto.response import FincaResponse
from fincas_backend.domain.models import FincaModel
from fincas_backend.domain.value_objects import (
    FincaId,
    FincaNombre,
    FincaPersonal,
    FincaProduccion,
    FincaSuperficie,
    FincaUbicacion,
)


def _build_finca_parts(
    command: CreateFincaCommand | UpdateFincaCommand,
) -> tuple[FincaNombre, FincaSuperficie, FincaPersonal, FincaUbicacion, FincaProduccion]:
    """Construir los objetos de valor compartidos de una finca desde un comando."""
    return (
        FincaNombre(command.nombre),
        FincaSuperficie.from_hectareas(command.num_hectareas),
        FincaPersonal(propietario=command.propietario, capataz=command.capataz),
        FincaUbicacion(pais=command.pais, departamento=command.departamento, ciudad=command.ciudad),
        FincaProduccion(
            produce_leche=command.produce_leche,
            produce_cereales=command.produce_cereales,
            produce_frutas=command.produce_frutas,
            produce_verduras=command.produce_verduras,
        ),
    )


class FincaApplicationMapper:
    """Convierte solicitudes, comandos, modelos de dominio y respuestas de finca."""

    @staticmethod
    def to_create_command(request: CreateFincaRequest) -> CreateFincaCommand:
        """Convertir una solicitud de creación en su comando de aplicación."""
        return CreateFincaCommand(
            nombre=request.nombre,
            num_hectareas=request.num_hectareas,
            propietario=request.propietario,
            capataz=request.capataz,
            departamento=request.departamento,
            ciudad=request.ciudad,
            pais=request.pais,
            produce_leche=request.produce_leche,
            produce_cereales=request.produce_cereales,
            produce_frutas=request.produce_frutas,
            produce_verduras=request.produce_verduras,
            finca_id=request.finca_id,
        )

    @staticmethod
    def to_update_command(finca_id: str, request: UpdateFincaRequest) -> UpdateFincaCommand:
        """Convertir una solicitud de actualización en su comando de aplicación."""
        return UpdateFincaCommand(
            finca_id=finca_id,
            nombre=request.nombre,
            num_hectareas=request.num_hectareas,
            propietario=request.propietario,
            capataz=request.capataz,
            departamento=request.departamento,
            ciudad=request.ciudad,
            pais=request.pais,
            produce_leche=request.produce_leche,
            produce_cereales=request.produce_cereales,
            produce_frutas=request.produce_frutas,
            produce_verduras=request.produce_verduras,
        )

    @staticmethod
    def from_create_command_to_model(command: CreateFincaCommand) -> FincaModel:
        """Construir un modelo de finca validando todos sus objetos de valor."""
        nombre, superficie, personal, ubicacion, produccion = _build_finca_parts(command)
        finca_id = FincaId(command.finca_id) if command.finca_id is not None else None
        return FincaModel.create(
            finca_id=finca_id,
            nombre=nombre,
            superficie=superficie,
            personal=personal,
            ubicacion=ubicacion,
            produccion=produccion,
        )

    @staticmethod
    def from_update_command_to_model(
        command: UpdateFincaCommand, existing: FincaModel
    ) -> FincaModel:
        """Actualizar una finca preservando su identificador y fecha de creación."""
        nombre, superficie, personal, ubicacion, produccion = _build_finca_parts(command)
        return existing.update(
            nombre=nombre,
            superficie=superficie,
            personal=personal,
            ubicacion=ubicacion,
            produccion=produccion,
        )

    @staticmethod
    def to_response(model: FincaModel) -> FincaResponse:
        """Transformar un modelo de finca en su DTO de respuesta."""
        return FincaResponse(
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
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
