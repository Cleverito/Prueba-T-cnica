from datetime import datetime

from sqlalchemy import ForeignKey, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Inscripcion(Base):
    """
    Entidad asociativa que resuelve la relación N:M entre votación y partido:
    un partido participa en una votación solo si está inscrito en ella.

    Restricciones (database/01_ddl.sql):
    - pk_inscripcion: (votacion_id, partido_id).
    - fk_inscripcion_votacion: ON DELETE CASCADE (sin votación no hay inscripción).
    - fk_inscripcion_partido: ON DELETE RESTRICT.
    Candidatos y votos referencian esta tabla con FK compuestas, de modo que
    la base rechaza un candidato o un voto de un partido no inscrito.
    """

    __tablename__ = "inscripcion"

    votacion_id: Mapped[int] = mapped_column(
        ForeignKey("votacion.id"), primary_key=True
    )
    partido_id: Mapped[int] = mapped_column(
        ForeignKey("partido.id"), primary_key=True
    )
    fecha_inscripcion: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    partido: Mapped["Partido"] = relationship(lazy="joined")

    def __repr__(self) -> str:
        return f"<Inscripcion votacion_id={self.votacion_id} partido_id={self.partido_id}>"
