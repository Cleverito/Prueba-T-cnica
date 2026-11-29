from fastapi import APIRouter, Depends

from app.auth import requiere_usuario
from app.services.bitacora_service import BitacoraService
from app.dependencies import get_bitacora_service
from app.schemas.bitacora_schema import BitacoraRegistro

# Solo lectura para administrador y testigo (RF-17). No hay endpoints para
# crear, modificar ni borrar: los registros los escribe el propio sistema.
router = APIRouter(dependencies=[Depends(requiere_usuario)])


@router.get("", response_model=list[BitacoraRegistro])
def consultar_bitacora(
    votacion_id: int | None = None,
    usuario: str | None = None,
    service: BitacoraService = Depends(get_bitacora_service),
):
    """Registros de la vista vw_bitacora_detalle, filtrables por votación o usuario."""
    return service.consultar(votacion_id=votacion_id, usuario=usuario)
