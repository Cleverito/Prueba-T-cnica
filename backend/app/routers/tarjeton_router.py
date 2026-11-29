from fastapi import APIRouter, Depends

from app.services.tarjeton_service import TarjetonService
from app.dependencies import get_tarjeton_service
from app.schemas.tarjeton_schema import TarjetonVotacion

router = APIRouter()


@router.get("", response_model=list[TarjetonVotacion])
def obtener_tarjeton(
    votacion_id: int | None = None,
    service: TarjetonService = Depends(get_tarjeton_service),
):
    """
    Público (RF-09): votaciones abiertas con sus partidos y candidatos.
    Es todo lo que el votante necesita para elegir; no incluye votos ni padrón.
    """
    return service.obtener(votacion_id)
