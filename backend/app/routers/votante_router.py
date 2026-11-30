from fastapi import APIRouter, Depends

from app.services.votante_service import VotanteService
from app.dependencies import get_votante_service
from app.schemas.votante_schema import (
    VotanteVerificarRequest,
    VotanteVerificarResponse,
)

router = APIRouter()


# NOTA DE DISEÑO: este router es el del votante (público) y solo verifica
# una cédula antes de votar. El CRUD del padrón está en
# /votaciones/{id}/votantes y es solo del administrador; ver
# docs/decisiones_diseno.md, puntos 6 y 26.


@router.post("/verificar", response_model=VotanteVerificarResponse)
def verificar_cedula(
    datos: VotanteVerificarRequest,
    service: VotanteService = Depends(get_votante_service),
):
    puede_votar, mensaje = service.verificar(datos.votacion_id, datos.cedula)
    return VotanteVerificarResponse(puede_votar=puede_votar, mensaje=mensaje)
