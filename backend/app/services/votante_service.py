"""
Service de Votante.

El padrón lo registra el administrador en cada votación (RF-08). Este
service solo responde si una cédula puede votar en una votación y, al
momento del voto, valida y bloquea su fila (ver VotoService).

Regla RN-13: se puede votar solo si la votación está abierta y la cédula
está en el padrón de esa votación con estado pendiente.
"""

from app.models.votante import Votante, EstadoVotante
from app.models.votacion import EstadoVotacion
from app.repositories.votante_repository import VotanteRepository
from app.repositories.votacion_repository import VotacionRepository
from app.exceptions.dominio_exceptions import RecursoNoEncontrado, VotanteNoHabilitado

_MENSAJES_ESTADO = {
    EstadoVotante.VOTO: "Esta cédula ya emitió su voto en esta votación.",
    EstadoVotante.BLOQUEADO: "Esta cédula está bloqueada y no puede votar.",
}
_NO_HABILITADA = "Esta cédula no está habilitada en esta votación."


class VotanteService:
    def __init__(self, repository: VotanteRepository, votacion_repository: VotacionRepository):
        self.repository = repository
        self.votacion_repository = votacion_repository

    def _mensaje_votacion_no_abierta(self, votacion_id: int) -> str | None:
        votacion = self.votacion_repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        if votacion.estado != EstadoVotacion.ABIERTA:
            return f"La votación '{votacion.nombre}' no está abierta ({votacion.estado})."
        return None

    def verificar(self, votacion_id: int, cedula: str) -> tuple[bool, str]:
        """
        Devuelve (puede_votar, mensaje) en vez de lanzar una excepción,
        porque "no puede votar" es una respuesta válida del dominio,
        no un error del sistema. No registra la cédula.
        """
        mensaje = self._mensaje_votacion_no_abierta(votacion_id)
        if mensaje:
            return False, mensaje

        votante = self.repository.obtener(votacion_id, cedula)
        if votante is None:
            return False, _NO_HABILITADA
        if votante.estado != EstadoVotante.PENDIENTE:
            return False, _MENSAJES_ESTADO[votante.estado]
        return True, "Puede proceder a votar."

    def validar_puede_votar(self, votacion_id: int, cedula: str) -> Votante:
        """
        Usado por VotoService dentro de la transacción del voto. Bloquea la
        fila del votante (SELECT FOR UPDATE) y lanza VotanteNoHabilitado si
        no puede votar. La votación ya fue validada como abierta por VotoService.
        """
        votante = self.repository.obtener_para_votar(votacion_id, cedula)
        if votante is None:
            raise VotanteNoHabilitado(_NO_HABILITADA)
        if votante.estado != EstadoVotante.PENDIENTE:
            raise VotanteNoHabilitado(_MENSAJES_ESTADO[votante.estado])
        return votante
