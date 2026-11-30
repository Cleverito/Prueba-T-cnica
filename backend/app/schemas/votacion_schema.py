from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.partido_schema import PartidoResponse


class VotacionCreate(BaseModel):
    """
    Datos para crear una votación. Siempre nace en estado borrador
    (RN-03), por eso el estado no se recibe aquí.
    """
    model_config = ConfigDict(str_strip_whitespace=True)

    nombre: str = Field(..., min_length=1, max_length=120)
    fecha_inicio: datetime
    fecha_cierre: datetime

    @model_validator(mode="after")
    def validar_fechas(self):
        # Misma regla que chk_votacion_fechas, validada antes de llegar a la base.
        if self.fecha_cierre <= self.fecha_inicio:
            raise ValueError("La fecha de cierre debe ser posterior a la fecha de inicio.")
        return self


class VotacionUpdate(VotacionCreate):
    """Datos modificables de una votación (solo mientras está en borrador)."""


class VotacionEstadoUpdate(BaseModel):
    """Nuevo estado de la votación. Las transiciones válidas las decide el Service."""
    estado: Literal["borrador", "abierta", "cerrada"]


class VotacionResponse(BaseModel):
    id: int
    nombre: str
    fecha_inicio: datetime
    fecha_cierre: datetime
    estado: str

    model_config = ConfigDict(from_attributes=True)


class InscripcionCreate(BaseModel):
    """Partido que se inscribe en la votación."""
    partido_id: int


class InscripcionResponse(BaseModel):
    votacion_id: int
    fecha_inscripcion: datetime
    partido: PartidoResponse

    model_config = ConfigDict(from_attributes=True)


class VotanteRegistrarRequest(BaseModel):
    """Cédula que el administrador agrega al padrón de la votación (RF-08)."""
    model_config = ConfigDict(str_strip_whitespace=True)

    # Misma regla que chk_votante_cedula: solo dígitos, de 6 a 10.
    cedula: str = Field(..., pattern=r"^[0-9]{6,10}$")


class VotanteRegistrarResponse(BaseModel):
    votacion_id: int
    cedula: str
    estado: str

    model_config = ConfigDict(from_attributes=True)


class VotanteEstadoUpdate(BaseModel):
    """
    Nuevo estado de una cédula del padrón. Solo 'pendiente' o 'bloqueado':
    el estado 'voto' lo asigna únicamente el registro del voto (RN-13).
    """
    estado: Literal["pendiente", "bloqueado"]


class VotantesLoteRequest(BaseModel):
    """Varias cédulas a la vez. El formato de cada una se revisa en el Service, para informar cuáles fallaron."""
    cedulas: list[str] = Field(..., min_length=1, max_length=5000)


class VotantesLoteResponse(BaseModel):
    registradas: int
    ya_registradas: list[str]
    invalidas: list[str]


class ParticipacionResponse(BaseModel):
    """
    Participación de una votación (vista vw_participacion). Solo conteos:
    nunca incluye cédulas ni permite saber quién votó (RF-15).
    """
    votacion_id: int
    votacion: str
    estado: str
    habilitados: int
    votaron: int
    votos_emitidos: int
    porcentaje: float | None = None
