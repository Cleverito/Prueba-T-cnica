from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EstadoVotante:
    """
    Constantes de los estados posibles de un votante (chk_votante_estado).
    Usar estas constantes en vez de strings sueltos evita errores de tipeo
    y centraliza los valores válidos en un solo lugar.
    """
    PENDIENTE = "pendiente"
    VOTO = "voto"
    BLOQUEADO = "bloqueado"

    TODOS = (PENDIENTE, VOTO, BLOQUEADO)


class Votante(Base):
    """
    Cédula habilitada en el padrón de una votación (entidad débil de Votación).
    Sirve únicamente para controlar que cada cédula vote una sola vez en esa
    votación. NO tiene relación con la tabla Voto (secreto del voto).

    Restricciones (database/01_ddl.sql):
    - pk_votante: (votacion_id, cedula). La misma cédula puede estar en el
      padrón de varias votaciones, pero solo una vez en cada una.
    - chk_votante_cedula: solo dígitos, de 6 a 10.
    - chk_votante_estado: pendiente, voto o bloqueado (DEFAULT 'pendiente').
    - fk_votante_votacion: ON DELETE CASCADE.

    Esta tabla NUNCA se expone completa vía API: no hay endpoint que liste
    el padrón ni que devuelva el estado de una cédula ajena.
    """

    __tablename__ = "votante"

    votacion_id: Mapped[int] = mapped_column(
        ForeignKey("votacion.id"), primary_key=True
    )
    cedula: Mapped[str] = mapped_column(String(15), primary_key=True)
    estado: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default=EstadoVotante.PENDIENTE,
        server_default=EstadoVotante.PENDIENTE,
    )

    def __repr__(self) -> str:
        return f"<Votante votacion_id={self.votacion_id} estado={self.estado!r}>"
