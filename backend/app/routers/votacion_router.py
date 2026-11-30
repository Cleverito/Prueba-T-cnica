from fastapi import APIRouter, Depends

from app.auth import requiere_admin, requiere_usuario
from app.models.usuario import Usuario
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
    VotanteEstadoUpdate,
    VotantesLoteRequest,
    VotantesLoteResponse,
    ParticipacionResponse,
)

router = APIRouter()

# Consultas: administrador o testigo. Cambios: solo administrador.
LECTURA = [Depends(requiere_usuario)]

# NOTA DE DISEÑO: el padrón (cédulas y su estado) solo lo consulta el
# administrador. El testigo ve la participación como conteos
# (vw_participacion). Ver docs/decisiones_diseno.md, puntos 6 y 26.


@router.get("", response_model=list[VotacionResponse], dependencies=LECTURA)
def listar_votaciones(service: VotacionService = Depends(get_votacion_service)):
    return service.listar_todas()


@router.get("/{votacion_id}", response_model=VotacionResponse, dependencies=LECTURA)
def obtener_votacion(votacion_id: int, service: VotacionService = Depends(get_votacion_service)):
    return service.obtener_por_id(votacion_id)


@router.post("", response_model=VotacionResponse, status_code=201)
def crear_votacion(
    datos: VotacionCreate,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.crear(datos.nombre, datos.fecha_inicio, datos.fecha_cierre, admin.id)


@router.put("/{votacion_id}", response_model=VotacionResponse)
def actualizar_votacion(
    votacion_id: int,
    datos: VotacionUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.actualizar(
        votacion_id, datos.nombre, datos.fecha_inicio, datos.fecha_cierre, admin.id
    )


@router.delete("/{votacion_id}", status_code=200)
def eliminar_votacion(
    votacion_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    service.eliminar(votacion_id, admin.id)
    return {"mensaje": "Votación eliminada correctamente"}


@router.patch("/{votacion_id}/estado", response_model=VotacionResponse)
def cambiar_estado(
    votacion_id: int,
    datos: VotacionEstadoUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.cambiar_estado(votacion_id, datos.estado, admin.id)


# ── Partidos inscritos ──
@router.get("/{votacion_id}/partidos", response_model=list[InscripcionResponse], dependencies=LECTURA)
def listar_partidos_inscritos(
    votacion_id: int, service: VotacionService = Depends(get_votacion_service)
):
    return service.listar_partidos(votacion_id)


@router.post("/{votacion_id}/partidos", response_model=InscripcionResponse, status_code=201)
def inscribir_partido(
    votacion_id: int,
    datos: InscripcionCreate,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.inscribir_partido(votacion_id, datos.partido_id, admin.id)


@router.delete("/{votacion_id}/partidos/{partido_id}", status_code=200)
def retirar_partido(
    votacion_id: int,
    partido_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    service.retirar_partido(votacion_id, partido_id, admin.id)
    return {"mensaje": "Partido retirado de la votación"}


# ── Padrón y participación ──
@router.get("/{votacion_id}/votantes", response_model=list[VotanteRegistrarResponse])
def listar_votantes(
    votacion_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    """Padrón de la votación, ordenado por cédula. Solo administrador."""
    return service.listar_votantes(votacion_id)


@router.get("/{votacion_id}/votantes/{cedula}", response_model=VotanteRegistrarResponse)
def obtener_votante(
    votacion_id: int,
    cedula: str,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.obtener_votante(votacion_id, cedula)


@router.put("/{votacion_id}/votantes/{cedula}", response_model=VotanteRegistrarResponse)
def cambiar_estado_votante(
    votacion_id: int,
    cedula: str,
    datos: VotanteEstadoUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    """Bloquea o desbloquea una cédula que aún no ha votado (votación no cerrada)."""
    return service.cambiar_estado_votante(votacion_id, cedula, datos.estado, admin.id)


@router.delete("/{votacion_id}/votantes/{cedula}", status_code=200)
def eliminar_votante(
    votacion_id: int,
    cedula: str,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    """Retira una cédula del padrón si aún no ha votado (votación no cerrada)."""
    service.eliminar_votante(votacion_id, cedula, admin.id)
    return {"mensaje": "Cédula retirada del padrón"}


@router.post("/{votacion_id}/votantes", response_model=VotanteRegistrarResponse, status_code=201)
def registrar_votante(
    votacion_id: int,
    datos: VotanteRegistrarRequest,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    return service.registrar_votante(votacion_id, datos.cedula, admin.id)


@router.post("/{votacion_id}/votantes/lote", response_model=VotantesLoteResponse)
def registrar_votantes_lote(
    votacion_id: int,
    datos: VotantesLoteRequest,
    admin: Usuario = Depends(requiere_admin),
    service: VotacionService = Depends(get_votacion_service),
):
    """Registra varias cédulas en el padrón en una sola transacción (hasta 5000)."""
    return service.registrar_votantes_lote(votacion_id, datos.cedulas, admin.id)


@router.get(
    "/{votacion_id}/participacion", response_model=ParticipacionResponse, dependencies=LECTURA
)
def obtener_participacion(
    votacion_id: int, service: VotacionService = Depends(get_votacion_service)
):
    return service.participacion(votacion_id)
