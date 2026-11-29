from fastapi import APIRouter, Depends

from app.services.voto_service import VotoService
from app.dependencies import get_voto_service
from app.schemas.voto_schema import VotoCreate, VotoResponse

router = APIRouter()


# NOTA DE DISEÑO: este router intencionalmente NO tiene PUT ni DELETE.
# Un voto, una vez registrado, es inmutable: permitir editarlo o
# borrarlo comprometería la integridad de cualquier proceso electoral.
# Ver docs/decisiones_diseno.md.


@router.get("", response_model=list[VotoResponse])
def listar_votos(
    votacion_id: int | None = None,
    service: VotoService = Depends(get_voto_service),
):
    """Lista los votos; con ?votacion_id= solo los de esa votación."""
    return service.listar(votacion_id)


@router.get("/{voto_id}", response_model=VotoResponse)
def obtener_voto(voto_id: int, service: VotoService = Depends(get_voto_service)):
    return service.obtener_por_id(voto_id)


@router.post("", response_model=VotoResponse, status_code=201)
def registrar_voto(
    datos: VotoCreate,
    cedula: str,
    service: VotoService = Depends(get_voto_service),
):
    """
    Registra un voto. La cédula se recibe como query param porque NO
    forma parte del cuerpo persistido del voto (recuerda: no existe
    relación entre Voto y Votante). Se usa únicamente para validar
    que esa cédula puede votar y marcarla como 'voto' tras el registro.
    """
    return service.registrar_voto(
        cedula=cedula,
        votacion_id=datos.votacion_id,
        candidato_id=datos.candidato_id,
        partido_id=datos.partido_id,
    )
