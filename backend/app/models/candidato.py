from sqlalchemy import String, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Candidato(Base):
    """
    Candidato postulado por un partido en una votación.

    Restricciones (database/01_ddl.sql):
    - fk_candidato_inscripcion: (votacion_id, partido_id) debe existir en
      inscripcion, es decir, el partido debe estar inscrito en esa votación.
      ON DELETE CASCADE: si se retira la inscripción, salen sus candidatos.
    - uq_candidato_numero: el número no se repite dentro del mismo partido
      en la misma votación (sí puede repetirse entre partidos o votaciones).
    - chk_candidato_numero: número entero positivo.
    - uq_candidato_id_votacion_partido: permite que fk_voto_candidato
      verifique que el candidato votado es de ese partido y esa votación.

    Como la FK es compuesta (hacia inscripcion y no hacia partido), la
    relación con Partido se declara con una condición de unión explícita
    y de solo lectura.
    """

    __tablename__ = "candidato"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    votacion_id: Mapped[int] = mapped_column(Integer, nullable=False)
    partido_id: Mapped[int] = mapped_column(Integer, nullable=False)
    numero: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)

    partido: Mapped["Partido"] = relationship(
        primaryjoin="Partido.id == foreign(Candidato.partido_id)",
        viewonly=True,
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<Candidato id={self.id} nombre={self.nombre!r} numero={self.numero}>"
