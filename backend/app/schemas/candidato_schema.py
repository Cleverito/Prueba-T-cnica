from pydantic import BaseModel, ConfigDict, Field

from app.schemas.partido_schema import PartidoResponse


class CandidatoCreate(BaseModel):
    """Datos requeridos para inscribir un candidato en una votación."""
    model_config = ConfigDict(str_strip_whitespace=True)

    votacion_id: int
    partido_id: int
    numero: int = Field(..., gt=0)  # chk_candidato_numero
    nombre: str = Field(..., min_length=1, max_length=120)


class CandidatoUpdate(BaseModel):
    """
    Datos permitidos al actualizar un candidato. La votación no cambia:
    para pasar a otra votación se inscribe un candidato nuevo.
    """
    model_config = ConfigDict(str_strip_whitespace=True)

    partido_id: int
    numero: int = Field(..., gt=0)
    nombre: str = Field(..., min_length=1, max_length=120)


class CandidatoResponse(BaseModel):
    """
    Forma en la que se devuelve un candidato al cliente.
    Incluye el objeto Partido completo anidado (no solo partido_id),
    para que el frontend pueda mostrar nombre y logo sin llamadas adicionales.
    """
    id: int
    votacion_id: int
    numero: int
    nombre: str
    partido: PartidoResponse

    model_config = ConfigDict(from_attributes=True)
