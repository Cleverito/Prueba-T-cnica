from datetime import datetime

from sqlalchemy import Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Voto(Base):
    """
    Voto emitido en una votación, a un candidato o directamente a un partido.

    Restricciones (database/01_ddl.sql):
    - fk_voto_inscripcion: (votacion_id, partido_id) debe existir en
      inscripcion: no se puede votar por un partido no inscrito.
    - fk_voto_candidato: si hay candidato, (candidato_id, votacion_id,
      partido_id) debe existir en candidato. La base de datos garantiza que
      el candidato votado es del partido y de la votación del voto.
    - Ambas FK son ON DELETE RESTRICT: nada que tenga votos puede borrarse.

    Reglas que se aplican en el backend (VotoService):
    - El partido se deriva del candidato; el cliente no lo envía.
    - Un voto es INMUTABLE: no existen endpoints PUT/DELETE.
    - NO existe relación alguna con la tabla Votante (secreto del voto).
    """

    __tablename__ = "voto"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    votacion_id: Mapped[int] = mapped_column(Integer, nullable=False)
    partido_id: Mapped[int] = mapped_column(Integer, nullable=False)
    candidato_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    candidato: Mapped["Candidato | None"] = relationship(
        primaryjoin="Candidato.id == foreign(Voto.candidato_id)",
        viewonly=True,
        lazy="joined",
    )
    partido: Mapped["Partido"] = relationship(
        primaryjoin="Partido.id == foreign(Voto.partido_id)",
        viewonly=True,
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<Voto id={self.id} votacion_id={self.votacion_id} partido_id={self.partido_id}>"
