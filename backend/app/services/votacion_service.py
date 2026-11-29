"""
Service de Votación.

Reglas de negocio que viven aquí (documento del proyecto, Tabla 6):
- RN-03: toda votación nace en borrador.
- RN-04: el estado solo avanza borrador -> abierta -> cerrada.
- RF-04: una votación solo se modifica o elimina mientras está en borrador.
- Los partidos solo se inscriben o retiran mientras la votación está en
  borrador (la oferta electoral no cambia una vez abierta).
- RF-08: el padrón se registra antes del cierre; una cédula solo una vez
  por votación (pk_votante).
"""

from app.models.votacion import Votacion, EstadoVotacion
from app.models.inscripcion import Inscripcion
from app.models.votante import Votante
from app.repositories.votacion_repository import VotacionRepository
from app.repositories.partido_repository import PartidoRepository
from app.repositories.votante_repository import VotanteRepository
from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    RecursoDuplicado,
    OperacionNoPermitida,
)


class VotacionService:
    def __init__(
        self,
        repository: VotacionRepository,
        partido_repository: PartidoRepository,
        votante_repository: VotanteRepository,
    ):
        self.repository = repository
        self.partido_repository = partido_repository
        self.votante_repository = votante_repository

    # ── Consulta ──
    def listar_todas(self) -> list[Votacion]:
        return self.repository.listar_todas()

    def obtener_por_id(self, votacion_id: int) -> Votacion:
        votacion = self.repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        return votacion

    def _exigir_borrador(self, votacion: Votacion, accion: str) -> None:
        if votacion.estado != EstadoVotacion.BORRADOR:
            raise OperacionNoPermitida(
                mensaje=f"No se puede {accion}: la votación '{votacion.nombre}' está {votacion.estado}",
                detalles={"votacion_id": votacion.id, "estado": votacion.estado},
            )

    def _validar_nombre_disponible(self, nombre: str, votacion_id_actual: int | None = None) -> None:
        existente = self.repository.obtener_por_nombre(nombre)
        if existente is not None and existente.id != votacion_id_actual:
            raise RecursoDuplicado("Votación", "nombre", nombre)

    # ── CRUD ──
    def crear(self, nombre: str, fecha_inicio, fecha_cierre) -> Votacion:
        self._validar_nombre_disponible(nombre)
        return self.repository.crear(nombre, fecha_inicio, fecha_cierre)

    def actualizar(self, votacion_id: int, nombre: str, fecha_inicio, fecha_cierre) -> Votacion:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "modificar la votación")
        self._validar_nombre_disponible(nombre, votacion_id_actual=votacion_id)
        return self.repository.actualizar(votacion, nombre, fecha_inicio, fecha_cierre)

    def eliminar(self, votacion_id: int) -> None:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "eliminar la votación")
        self.repository.eliminar(votacion)

    def cambiar_estado(self, votacion_id: int, nuevo_estado: str) -> Votacion:
        votacion = self.obtener_por_id(votacion_id)
        siguiente = EstadoVotacion.TRANSICIONES.get(votacion.estado)
        if nuevo_estado != siguiente:
            raise OperacionNoPermitida(
                mensaje=(
                    f"Transición no permitida: {votacion.estado} -> {nuevo_estado}. "
                    "El estado solo avanza borrador -> abierta -> cerrada."
                ),
                detalles={"estado_actual": votacion.estado, "estado_solicitado": nuevo_estado},
            )
        return self.repository.cambiar_estado(votacion, nuevo_estado)

    # ── Partidos inscritos ──
    def listar_partidos(self, votacion_id: int) -> list[Inscripcion]:
        self.obtener_por_id(votacion_id)
        return self.repository.listar_inscripciones(votacion_id)

    def inscribir_partido(self, votacion_id: int, partido_id: int) -> Inscripcion:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "inscribir partidos")
        if self.partido_repository.obtener_por_id(partido_id) is None:
            raise RecursoNoEncontrado("Partido", partido_id)
        if self.repository.obtener_inscripcion(votacion_id, partido_id) is not None:
            raise RecursoDuplicado("Inscripción", "partido_id", partido_id)
        return self.repository.inscribir(votacion_id, partido_id)

    def retirar_partido(self, votacion_id: int, partido_id: int) -> None:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "retirar partidos")
        inscripcion = self.repository.obtener_inscripcion(votacion_id, partido_id)
        if inscripcion is None:
            raise RecursoNoEncontrado("Inscripción del partido", partido_id)
        self.repository.retirar_inscripcion(inscripcion)

    # ── Padrón ──
    def registrar_votante(self, votacion_id: int, cedula: str) -> Votante:
        votacion = self.obtener_por_id(votacion_id)
        if votacion.estado == EstadoVotacion.CERRADA:
            raise OperacionNoPermitida(
                mensaje=f"No se pueden registrar votantes: la votación '{votacion.nombre}' está cerrada",
                detalles={"votacion_id": votacion_id},
            )
        if self.votante_repository.obtener(votacion_id, cedula) is not None:
            raise RecursoDuplicado("Votante", "cedula", cedula)
        return self.votante_repository.crear(votacion_id, cedula)

    def participacion(self, votacion_id: int) -> dict:
        self.obtener_por_id(votacion_id)
        return self.repository.participacion(votacion_id)
