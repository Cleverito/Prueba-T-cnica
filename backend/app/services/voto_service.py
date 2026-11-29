"""
Service de Voto.

Aquí vive la decisión de diseño más importante del sistema: el partido de
un voto debe coincidir con el partido real del candidato. En vez de validar
y rechazar, el backend construye el voto de forma que la inconsistencia sea
imposible (el cliente nunca envía partido_id cuando hay candidato_id; este
Service lo deriva). Además, desde la versión 2 del esquema, la base de datos
lo garantiza por su cuenta con la FK compuesta fk_voto_candidato.

También aplica el patrón Factory Method: _construir_voto() centraliza
la decisión de CÓMO se construye un voto según su tipo (a candidato vs.
a partido directo), en vez de repetir esa lógica condicional en el
router o en cualquier otro lugar que necesite crear un voto.
"""

from sqlalchemy.orm import Session

from app.models.voto import Voto
from app.models.votacion import EstadoVotacion
from app.repositories.voto_repository import VotoRepository
from app.repositories.candidato_repository import CandidatoRepository
from app.repositories.partido_repository import PartidoRepository
from app.repositories.votacion_repository import VotacionRepository
from app.services.votante_service import VotanteService
from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    ValidacionFallida,
    OperacionNoPermitida,
)


class VotoService:
    def __init__(
        self,
        db: Session,
        repository: VotoRepository,
        candidato_repository: CandidatoRepository,
        partido_repository: PartidoRepository,
        votacion_repository: VotacionRepository,
        votante_service: VotanteService,
    ):
        self.db = db
        self.repository = repository
        self.candidato_repository = candidato_repository
        self.partido_repository = partido_repository
        self.votacion_repository = votacion_repository
        self.votante_service = votante_service

    def listar(self, votacion_id: int | None = None) -> list[Voto]:
        return self.repository.listar(votacion_id)

    def obtener_por_id(self, voto_id: int) -> Voto:
        voto = self.repository.obtener_por_id(voto_id)
        if voto is None:
            raise RecursoNoEncontrado("Voto", voto_id)
        return voto

    def _validar_votacion_abierta(self, votacion_id: int) -> None:
        """RN-13: solo se aceptan votos con la votación abierta."""
        votacion = self.votacion_repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        if votacion.estado != EstadoVotacion.ABIERTA:
            raise OperacionNoPermitida(
                mensaje=f"La votación '{votacion.nombre}' no está abierta ({votacion.estado})",
                detalles={"votacion_id": votacion_id, "estado": votacion.estado},
            )

    def _construir_voto(
        self, votacion_id: int, candidato_id: int | None, partido_id: int | None
    ) -> tuple[int, int | None]:
        """
        Factory Method: decide cómo construir los datos de un voto según
        su tipo. Devuelve (partido_id_final, candidato_id_final).

        - Voto a candidato: el partido se deriva del candidato, que además
          debe pertenecer a la votación del voto.
        - Voto directo a partido: el partido debe existir y estar inscrito
          en la votación.
        """
        if candidato_id is not None:
            candidato = self.candidato_repository.obtener_por_id(candidato_id)
            if candidato is None:
                raise RecursoNoEncontrado("Candidato", candidato_id)
            if candidato.votacion_id != votacion_id:
                raise ValidacionFallida(
                    "El candidato no pertenece a esta votación",
                    detalles={"candidato_id": candidato_id, "votacion_id": votacion_id},
                )
            # El partido SIEMPRE se deriva del candidato real, nunca del cliente.
            return candidato.partido_id, candidato_id

        # Voto directo a partido (sin candidato)
        if self.partido_repository.obtener_por_id(partido_id) is None:
            raise RecursoNoEncontrado("Partido", partido_id)
        if self.votacion_repository.obtener_inscripcion(votacion_id, partido_id) is None:
            raise ValidacionFallida(
                "El partido no está inscrito en esta votación",
                detalles={"partido_id": partido_id, "votacion_id": votacion_id},
            )
        return partido_id, None

    def registrar_voto(
        self, cedula: str, votacion_id: int, candidato_id: int | None, partido_id: int | None
    ) -> Voto:
        """
        Registra un voto completo. Esta es la operación más sensible del
        sistema: combina la validación del votante, la derivación del
        partido y la actualización del estado del votante en una ÚNICA
        transacción atómica (un solo commit al final).

        Si cualquier paso falla, se hace rollback de TODO: nunca debe
        quedar un voto insertado sin que el votante quede marcado, ni
        viceversa (eso permitiría votar dos veces).
        """
        try:
            # 1. La votación debe existir y estar abierta
            self._validar_votacion_abierta(votacion_id)

            # 2. Validar y BLOQUEAR la fila del votante (SELECT FOR UPDATE)
            votante = self.votante_service.validar_puede_votar(votacion_id, cedula)

            # 3. Derivar partido_id/candidato_id correctos (Factory Method)
            partido_id_final, candidato_id_final = self._construir_voto(
                votacion_id, candidato_id, partido_id
            )

            # 4. Crear el voto (usa flush, no commit: ver VotoRepository)
            voto = self.repository.crear(
                votacion_id=votacion_id,
                partido_id=partido_id_final,
                candidato_id=candidato_id_final,
            )

            # 5. Marcar el votante como que ya votó (usa flush, no commit)
            self.votante_service.repository.marcar_como_voto(votante)

            # 6. Confirmar AMBAS operaciones en una sola transacción atómica
            self.db.commit()

            return self.repository.obtener_por_id(voto.id)

        except Exception:
            self.db.rollback()
            raise
