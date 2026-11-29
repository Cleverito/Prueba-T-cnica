from fastapi import APIRouter, Depends

from app.auth import requiere_usuario
from app.models.usuario import Usuario
from app.services.resultados_service import ResultadosService
from app.dependencies import get_resultados_service
from app.schemas.resultados_schema import ResultadosResponse

router = APIRouter()


@router.get("", response_model=ResultadosResponse)
def obtener_resultados(
    votacion_id: int,
    usuario: Usuario = Depends(requiere_usuario),
    service: ResultadosService = Depends(get_resultados_service),
):
    """
    Resultados por partido y candidato de una votación (?votacion_id=).
    El administrador los ve siempre; el testigo, solo con la votación cerrada (RF-14).
    """
    return service.calcular(votacion_id, usuario)
