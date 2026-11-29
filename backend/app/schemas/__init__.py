from app.schemas.partido_schema import PartidoCreate, PartidoUpdate, PartidoResponse
from app.schemas.candidato_schema import CandidatoCreate, CandidatoUpdate, CandidatoResponse
from app.schemas.voto_schema import VotoCreate, VotoResponse
from app.schemas.votante_schema import VotanteVerificarRequest, VotanteVerificarResponse
from app.schemas.resultados_schema import ResultadoCandidato, ResultadoPartido, ResultadosResponse
from app.schemas.votacion_schema import (
    VotacionCreate, VotacionUpdate, VotacionEstadoUpdate, VotacionResponse,
    InscripcionCreate, InscripcionResponse,
    VotanteRegistrarRequest, VotanteRegistrarResponse,
    ParticipacionResponse,
)
from app.schemas.usuario_schema import TokenResponse, UsuarioResponse, TestigoCreate, VencimientoUpdate
from app.schemas.bitacora_schema import BitacoraRegistro
from app.schemas.tarjeton_schema import TarjetonVotacion, TarjetonPartido, TarjetonCandidato

__all__ = [
    "PartidoCreate", "PartidoUpdate", "PartidoResponse",
    "CandidatoCreate", "CandidatoUpdate", "CandidatoResponse",
    "VotoCreate", "VotoResponse",
    "VotanteVerificarRequest", "VotanteVerificarResponse",
    "ResultadoCandidato", "ResultadoPartido", "ResultadosResponse",
    "VotacionCreate", "VotacionUpdate", "VotacionEstadoUpdate", "VotacionResponse",
    "InscripcionCreate", "InscripcionResponse",
    "VotanteRegistrarRequest", "VotanteRegistrarResponse",
    "ParticipacionResponse",
    "TokenResponse", "UsuarioResponse", "TestigoCreate", "VencimientoUpdate",
    "BitacoraRegistro",
    "TarjetonVotacion", "TarjetonPartido", "TarjetonCandidato",
]
