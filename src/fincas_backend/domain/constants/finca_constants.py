"""Constantes de validación y conversión del dominio para la entidad de finca."""

from decimal import Decimal

HECTARE_TO_SQM = Decimal("10000")
FINCA_ID_MAX_LENGTH = 36
FINCA_NOMBRE_MIN_LENGTH = 3
FINCA_NOMBRE_MAX_LENGTH = 100
FINCA_PERSONAL_MIN_LENGTH = 3
FINCA_PERSONAL_MAX_LENGTH = 100
FINCA_UBICACION_MAX_LENGTH = 60
FINCA_DEFAULT_PAIS = "Colombia"
