from fastapi import APIRouter, Depends

from app.services.resultados_service import ResultadosService
from app.dependencies import get_resultados_service
from app.schemas.resultados_schema import ResultadosResponse

router = APIRouter()


@router.get("", response_model=ResultadosResponse)
def obtener_resultados(
    votacion_id: int,
    service: ResultadosService = Depends(get_resultados_service),
):
    """Resultados por partido y candidato de una votación (?votacion_id=)."""
    return service.calcular(votacion_id)
