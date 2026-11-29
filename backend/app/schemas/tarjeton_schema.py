from datetime import datetime

from pydantic import BaseModel


class TarjetonCandidato(BaseModel):
    candidato_id: int
    numero: int
    nombre: str


class TarjetonPartido(BaseModel):
    partido_id: int
    partido: str
    logo_url: str | None = None
    candidatos: list[TarjetonCandidato]


class TarjetonVotacion(BaseModel):
    """Votación abierta con sus partidos inscritos y candidatos (vw_oferta_electoral)."""
    votacion_id: int
    votacion: str
    fecha_cierre: datetime
    partidos: list[TarjetonPartido]
