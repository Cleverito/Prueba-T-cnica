from fastapi import APIRouter, Depends

from app.services.voto_service import VotoService
from app.dependencies import get_voto_service
from app.schemas.voto_schema import VotoCreate, VotoResponse

router = APIRouter()


# NOTA DE DISEÑO: este router intencionalmente solo tiene POST.
# - Sin PUT ni DELETE: un voto, una vez registrado, es inmutable (además,
#   trg_voto_inmutable lo impide en la base).
# - Sin GET: nadie consulta votos individuales; administrador y testigo
#   consultan solo resultados agregados (GET /resultados), como define el
#   documento del proyecto (Tabla 3).
# Es un endpoint público: el votante no tiene cuenta; lo habilita su cédula.
# Ver docs/decisiones_diseno.md.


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
