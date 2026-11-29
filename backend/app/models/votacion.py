from datetime import datetime

from sqlalchemy import String, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EstadoVotacion:
    """Estados posibles de una votación (chk_votacion_estado)."""
    BORRADOR = "borrador"
    ABIERTA = "abierta"
    CERRADA = "cerrada"

    TODOS = (BORRADOR, ABIERTA, CERRADA)

    # RN-04: solo se avanza borrador -> abierta -> cerrada; nunca se retrocede.
    TRANSICIONES = {
        BORRADOR: ABIERTA,
        ABIERTA: CERRADA,
    }


class Votacion(Base):
    """
    Proceso electoral independiente: agrupa partidos inscritos, candidatos,
    padrón de votantes y votos, con un conteo separado del de las demás.

    La estructura y las restricciones viven en database/01_ddl.sql (fuente
    de verdad). Este modelo solo mapea las columnas para usarlas desde Python:
    - uq_votacion_nombre: el nombre no se repite.
    - chk_votacion_fechas: fecha_cierre > fecha_inicio.
    - chk_votacion_estado: borrador, abierta o cerrada (DEFAULT 'borrador').
    """

    __tablename__ = "votacion"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(120), nullable=False)
    fecha_inicio: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fecha_cierre: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    estado: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=EstadoVotacion.BORRADOR
    )

    def __repr__(self) -> str:
        return f"<Votacion id={self.id} nombre={self.nombre!r} estado={self.estado!r}>"
