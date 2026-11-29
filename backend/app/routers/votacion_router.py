from fastapi import APIRouter, Depends

from app.services.votacion_service import VotacionService
from app.dependencies import get_votacion_service
from app.schemas.votacion_schema import (
    VotacionCreate,
    VotacionUpdate,
    VotacionEstadoUpdate,
    VotacionResponse,
    InscripcionCreate,
    InscripcionResponse,
    VotanteRegistrarRequest,
    VotanteRegistrarResponse,
    ParticipacionResponse,
)

router = APIRouter()


# NOTA DE DISEÑO: el padrón se registra cédula por cédula y NUNCA se lista.
# No existe GET /votaciones/{id}/votantes: la participación se consulta
# solo como conteos (vw_participacion). Ver docs/decisiones_diseno.md.


@router.get("", response_model=list[VotacionResponse])
def listar_votaciones(service: VotacionService = Depends(get_votacion_service)):
    return service.listar_todas()


@router.get("/{votacion_id}", response_model=VotacionResponse)
def obtener_votacion(votacion_id: int, service: VotacionService = Depends(get_votacion_service)):
    return service.obtener_por_id(votacion_id)


@router.post("", response_model=VotacionResponse, status_code=201)
def crear_votacion(datos: VotacionCreate, service: VotacionService = Depends(get_votacion_service)):
    return service.crear(datos.nombre, datos.fecha_inicio, datos.fecha_cierre)


@router.put("/{votacion_id}", response_model=VotacionResponse)
def actualizar_votacion(
    votacion_id: int,
    datos: VotacionUpdate,
    service: VotacionService = Depends(get_votacion_service),
):
    return service.actualizar(votacion_id, datos.nombre, datos.fecha_inicio, datos.fecha_cierre)


@router.delete("/{votacion_id}", status_code=200)
def eliminar_votacion(votacion_id: int, service: VotacionService = Depends(get_votacion_service)):
    service.eliminar(votacion_id)
    return {"mensaje": "Votación eliminada correctamente"}


@router.patch("/{votacion_id}/estado", response_model=VotacionResponse)
def cambiar_estado(
    votacion_id: int,
    datos: VotacionEstadoUpdate,
    service: VotacionService = Depends(get_votacion_service),
):
    return service.cambiar_estado(votacion_id, datos.estado)


# ── Partidos inscritos ──
@router.get("/{votacion_id}/partidos", response_model=list[InscripcionResponse])
def listar_partidos_inscritos(
    votacion_id: int, service: VotacionService = Depends(get_votacion_service)
):
    return service.listar_partidos(votacion_id)


@router.post("/{votacion_id}/partidos", response_model=InscripcionResponse, status_code=201)
def inscribir_partido(
    votacion_id: int,
    datos: InscripcionCreate,
    service: VotacionService = Depends(get_votacion_service),
):
    return service.inscribir_partido(votacion_id, datos.partido_id)


@router.delete("/{votacion_id}/partidos/{partido_id}", status_code=200)
def retirar_partido(
    votacion_id: int, partido_id: int, service: VotacionService = Depends(get_votacion_service)
):
    service.retirar_partido(votacion_id, partido_id)
    return {"mensaje": "Partido retirado de la votación"}


# ── Padrón y participación ──
@router.post("/{votacion_id}/votantes", response_model=VotanteRegistrarResponse, status_code=201)
def registrar_votante(
    votacion_id: int,
    datos: VotanteRegistrarRequest,
    service: VotacionService = Depends(get_votacion_service),
):
    return service.registrar_votante(votacion_id, datos.cedula)


@router.get("/{votacion_id}/participacion", response_model=ParticipacionResponse)
def obtener_participacion(
    votacion_id: int, service: VotacionService = Depends(get_votacion_service)
):
    return service.participacion(votacion_id)
