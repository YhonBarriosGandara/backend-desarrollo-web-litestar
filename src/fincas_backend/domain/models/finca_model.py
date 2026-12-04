"""Modelo de dominio para la entidad de finca y sus operaciones de actualización."""

from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from typing import Self

from fincas_backend.domain.value_objects import (
    FincaId,
    FincaNombre,
    FincaPersonal,
    FincaProduccion,
    FincaSuperficie,
    FincaUbicacion,
)


@dataclass(frozen=True, slots=True)
class FincaModel:
    """Entidad inmutable de dominio que representa una finca registrada."""

    id: FincaId
    nombre: FincaNombre
    superficie: FincaSuperficie
    personal: FincaPersonal
    ubicacion: FincaUbicacion
    produccion: FincaProduccion
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def create(
        cls,
        *,
        nombre: FincaNombre,
        superficie: FincaSuperficie,
        personal: FincaPersonal,
        ubicacion: FincaUbicacion,
        produccion: FincaProduccion,
        finca_id: FincaId | None = None,
    ) -> Self:
        """Crear una nueva finca generando un identificador único cuando no se suministra."""
        return cls(
            id=finca_id if finca_id is not None else FincaId.generate(),
            nombre=nombre,
            superficie=superficie,
            personal=personal,
            ubicacion=ubicacion,
            produccion=produccion,
        )

    @classmethod
    def from_primitives(
        cls,
        *,
        finca_id: str,
        nombre: str,
        num_hectareas: Decimal | int | float | str,
        metros_cuadrados: Decimal | int | float | str | None = None,
        propietario: str,
        capataz: str,
        pais: str | None,
        departamento: str,
        ciudad: str,
        produce_leche: bool = False,
        produce_cereales: bool = False,
        produce_frutas: bool = False,
        produce_verduras: bool = False,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> Self:
        """Reconstruir el modelo de finca validando y normalizando valores primitivos."""
        return cls(
            id=FincaId(finca_id),
            nombre=FincaNombre(nombre),
            superficie=FincaSuperficie(
                num_hectareas=num_hectareas,  # type: ignore[arg-type]
                metros_cuadrados=metros_cuadrados,  # type: ignore[arg-type]
            ),
            personal=FincaPersonal(propietario=propietario, capataz=capataz),
            ubicacion=FincaUbicacion(
                pais=pais,
                departamento=departamento,
                ciudad=ciudad,
            ),
            produccion=FincaProduccion(
                produce_leche=produce_leche,
                produce_cereales=produce_cereales,
                produce_frutas=produce_frutas,
                produce_verduras=produce_verduras,
            ),
            created_at=created_at,
            updated_at=updated_at,
        )

    def update(
        self,
        *,
        nombre: FincaNombre,
        superficie: FincaSuperficie,
        personal: FincaPersonal,
        ubicacion: FincaUbicacion,
        produccion: FincaProduccion,
    ) -> Self:
        """Devolver una copia actualizada conservando el identificador y la fecha de creación."""
        return replace(
            self,
            nombre=nombre,
            superficie=superficie,
            personal=personal,
            ubicacion=ubicacion,
            produccion=produccion,
        )
