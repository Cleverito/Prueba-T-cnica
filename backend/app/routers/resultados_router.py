from fastapi import APIRouter, Depends

from app.auth import requiere_usuario
from app.models.usuario import Usuario
from app.services.resultados_service import ResultadosService
from app.dependencies import get_resultados_service
from app.schemas.resultados_schema import ResultadosResponse, GanadorVotacion

router = APIRouter()


@router.get("", response_model=ResultadosResponse)
def obtener_resultados(
    votacion_id: int,
    usuario: Usuario = Depends(requiere_usuario),
    service: ResultadosService = Depends(get_resultados_service),
):
    """
    Resultados por partido y candidato de una votación (?votacion_id=).
    Solo con la votación cerrada, para cualquier rol (RF-14); antes, 409.
    """
    return service.calcular(votacion_id, usuario)


@router.get("/ganadores", response_model=list[GanadorVotacion])
def obtener_ganadores(
    usuario: Usuario = Depends(requiere_usuario),
    service: ResultadosService = Depends(get_resultados_service),
):
    """
    Partido ganador de cada votación cerrada (subconsulta correlacionada
    sobre vw_resultados_partido). En un empate aparecen todos los empatados.
    """
    return service.ganadores()
