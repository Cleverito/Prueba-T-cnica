"""
Service de Candidato.

Reglas de negocio que viven aquí:
- RN-06: todo candidato pertenece a una votación y a un partido inscrito
  en ella (la base lo garantiza con fk_candidato_inscripcion; aquí se
  valida antes para devolver un mensaje claro).
- RN-07: el número no se repite dentro del partido en esa votación.
- RN-08: los candidatos solo se inscriben, modifican o eliminan mientras
  la votación está en borrador.
- RF-16: cada cambio queda en la bitácora, en la misma transacción.
"""

from app.models.candidato import Candidato
from app.models.votacion import Votacion, EstadoVotacion
from app.repositories.candidato_repository import CandidatoRepository
from app.repositories.votacion_repository import VotacionRepository
from app.repositories.bitacora_repository import BitacoraRepository
from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    RecursoDuplicado,
    ValidacionFallida,
    OperacionNoPermitida,
)


class CandidatoService:
    def __init__(
        self,
        repository: CandidatoRepository,
        votacion_repository: VotacionRepository,
        bitacora: BitacoraRepository,
    ):
        self.repository = repository
        self.votacion_repository = votacion_repository
        self.bitacora = bitacora
        self.db = repository.db

    def listar(self, votacion_id: int | None = None) -> list[Candidato]:
        return self.repository.listar(votacion_id)

    def obtener_por_id(self, candidato_id: int) -> Candidato:
        candidato = self.repository.obtener_por_id(candidato_id)
        if candidato is None:
            raise RecursoNoEncontrado("Candidato", candidato_id)
        return candidato

    def _obtener_votacion_en_borrador(self, votacion_id: int, accion: str) -> Votacion:
        votacion = self.votacion_repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        if votacion.estado != EstadoVotacion.BORRADOR:
            raise OperacionNoPermitida(
                mensaje=(
                    f"No se puede {accion}: la votación '{votacion.nombre}' está "
                    f"{votacion.estado} y los candidatos solo cambian en borrador"
                ),
                detalles={"votacion_id": votacion_id, "estado": votacion.estado},
            )
        return votacion

    def _validar_partido_inscrito(self, votacion_id: int, partido_id: int) -> None:
        if self.votacion_repository.obtener_inscripcion(votacion_id, partido_id) is None:
            raise ValidacionFallida(
                "El partido no está inscrito en esta votación",
                detalles={"votacion_id": votacion_id, "partido_id": partido_id},
            )

    def _validar_numero_disponible(
        self, votacion_id: int, partido_id: int, numero: int, candidato_id_actual: int | None = None
    ) -> None:
        """
        Valida uq_candidato_numero. Al actualizar se excluye el propio id
        (de lo contrario, un candidato "chocaría" consigo mismo).
        """
        existente = self.repository.obtener_por_numero(votacion_id, partido_id, numero)
        if existente is not None and existente.id != candidato_id_actual:
            raise RecursoDuplicado(
                "Candidato", "numero", numero,
                mensaje=f"El número {numero} ya lo tiene otro candidato de este partido en esta votación",
            )

    def crear(self, votacion_id: int, partido_id: int, numero: int, nombre: str,
              usuario_id: int) -> Candidato:
        votacion = self._obtener_votacion_en_borrador(votacion_id, "inscribir candidatos")
        self._validar_partido_inscrito(votacion_id, partido_id)
        self._validar_numero_disponible(votacion_id, partido_id, numero)
        candidato = self.repository.crear(votacion_id, partido_id, numero, nombre)
        self.bitacora.registrar(usuario_id, "crear", "candidato", votacion_id,
                                f"Candidato {numero} '{nombre}' inscrito en '{votacion.nombre}'")
        self.db.commit()
        return self.obtener_por_id(candidato.id)

    def actualizar(self, candidato_id: int, partido_id: int, numero: int, nombre: str,
                   usuario_id: int) -> Candidato:
        candidato = self.obtener_por_id(candidato_id)
        votacion = self._obtener_votacion_en_borrador(candidato.votacion_id, "modificar candidatos")
        self._validar_partido_inscrito(candidato.votacion_id, partido_id)
        self._validar_numero_disponible(
            candidato.votacion_id, partido_id, numero, candidato_id_actual=candidato_id
        )
        self.repository.actualizar(candidato, partido_id, numero, nombre)
        self.bitacora.registrar(usuario_id, "modificar", "candidato", candidato.votacion_id,
                                f"Candidato {numero} '{nombre}' modificado en '{votacion.nombre}'")
        self.db.commit()
        self.db.expire(candidato)  # vuelve a cargar el partido si cambió
        return self.obtener_por_id(candidato_id)

    def eliminar(self, candidato_id: int, usuario_id: int) -> None:
        candidato = self.obtener_por_id(candidato_id)

        if self.repository.tiene_votos(candidato_id):
            raise OperacionNoPermitida(
                mensaje=(
                    f"No se puede eliminar al candidato '{candidato.nombre}' "
                    "porque ya tiene votos registrados"
                ),
                detalles={"candidato_id": candidato_id, "candidato_nombre": candidato.nombre},
            )

        votacion = self._obtener_votacion_en_borrador(candidato.votacion_id, "eliminar candidatos")
        detalle = f"Candidato {candidato.numero} '{candidato.nombre}' eliminado de '{votacion.nombre}'"
        votacion_id = candidato.votacion_id
        self.repository.eliminar(candidato)
        self.bitacora.registrar(usuario_id, "eliminar", "candidato", votacion_id, detalle)
        self.db.commit()
