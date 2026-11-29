from fastapi import APIRouter, Depends

from app.auth import requiere_admin, requiere_usuario
from app.models.usuario import Usuario
from app.services.candidato_service import CandidatoService
from app.dependencies import get_candidato_service
from app.schemas.candidato_schema import (
    CandidatoCreate,
    CandidatoUpdate,
    CandidatoResponse,
)

router = APIRouter()

LECTURA = [Depends(requiere_usuario)]


@router.get("", response_model=list[CandidatoResponse], dependencies=LECTURA)
def listar_candidatos(
    votacion_id: int | None = None,
    service: CandidatoService = Depends(get_candidato_service),
):
    """Lista los candidatos; con ?votacion_id= solo los de esa votación."""
    return service.listar(votacion_id)


@router.get("/{candidato_id}", response_model=CandidatoResponse, dependencies=LECTURA)
def obtener_candidato(
    candidato_id: int, service: CandidatoService = Depends(get_candidato_service)
):
    return service.obtener_por_id(candidato_id)


@router.post("", response_model=CandidatoResponse, status_code=201)
def crear_candidato(
    datos: CandidatoCreate,
    admin: Usuario = Depends(requiere_admin),
    service: CandidatoService = Depends(get_candidato_service),
):
    return service.crear(
        votacion_id=datos.votacion_id,
        partido_id=datos.partido_id,
        numero=datos.numero,
        nombre=datos.nombre,
        usuario_id=admin.id,
    )


@router.put("/{candidato_id}", response_model=CandidatoResponse)
def actualizar_candidato(
    candidato_id: int,
    datos: CandidatoUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: CandidatoService = Depends(get_candidato_service),
):
    return service.actualizar(
        candidato_id,
        partido_id=datos.partido_id,
        numero=datos.numero,
        nombre=datos.nombre,
        usuario_id=admin.id,
    )


@router.delete("/{candidato_id}", status_code=200)
def eliminar_candidato(
    candidato_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: CandidatoService = Depends(get_candidato_service),
):
    service.eliminar(candidato_id, admin.id)
    return {"mensaje": "Candidato eliminado correctamente"}
