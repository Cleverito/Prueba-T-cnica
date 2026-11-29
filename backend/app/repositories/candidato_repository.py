"""
Repository de Candidato.

Responsabilidad única: leer y escribir candidatos en la base de datos.
"""

from sqlalchemy.orm import Session

from app.models.candidato import Candidato
from app.models.voto import Voto


class CandidatoRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self, votacion_id: int | None = None) -> list[Candidato]:
        # El partido se carga en la misma consulta (lazy="joined" en el modelo),
        # así se evita una consulta extra por candidato (problema N+1).
        consulta = self.db.query(Candidato)
        if votacion_id is not None:
            consulta = consulta.filter(Candidato.votacion_id == votacion_id)
        return consulta.order_by(Candidato.votacion_id, Candidato.partido_id, Candidato.numero).all()

    def obtener_por_id(self, candidato_id: int) -> Candidato | None:
        return self.db.query(Candidato).filter(Candidato.id == candidato_id).first()

    def obtener_por_numero(self, votacion_id: int, partido_id: int, numero: int) -> Candidato | None:
        """Usado para validar uq_candidato_numero antes de escribir."""
        return (
            self.db.query(Candidato)
            .filter(
                Candidato.votacion_id == votacion_id,
                Candidato.partido_id == partido_id,
                Candidato.numero == numero,
            )
            .first()
        )

    def crear(self, votacion_id: int, partido_id: int, numero: int, nombre: str) -> Candidato:
        candidato = Candidato(
            votacion_id=votacion_id, partido_id=partido_id, numero=numero, nombre=nombre
        )
        self.db.add(candidato)
        self.db.commit()
        return self.obtener_por_id(candidato.id)

    def actualizar(self, candidato: Candidato, partido_id: int, numero: int, nombre: str) -> Candidato:
        candidato.partido_id = partido_id
        candidato.numero = numero
        candidato.nombre = nombre
        self.db.commit()
        self.db.expire(candidato)
        return self.obtener_por_id(candidato.id)

    def tiene_votos(self, candidato_id: int) -> bool:
        """Verifica si el candidato tiene votos asociados, antes de borrar."""
        return (
            self.db.query(Voto.id).filter(Voto.candidato_id == candidato_id).first()
            is not None
        )

    def eliminar(self, candidato: Candidato) -> None:
        self.db.delete(candidato)
        self.db.commit()
