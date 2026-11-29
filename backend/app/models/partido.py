from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Partido(Base):
    """
    Partido político. Existe una sola vez en el sistema y se inscribe en
    cada votación en la que participa (tabla inscripcion).

    Restricciones (database/01_ddl.sql):
    - uq_partido_nombre: el nombre es único en todo el sistema.
    - chk_partido_logo_url: el logo es opcional; si existe, es una URL
      http(s) o una ruta /static/logos/ de un archivo subido a la API.
    - fk_inscripcion_partido (ON DELETE RESTRICT): un partido inscrito en
      alguna votación no puede eliminarse.
    """

    __tablename__ = "partido"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    logo_url: Mapped[str | None] = mapped_column(String(255), nullable=True)

    def __repr__(self) -> str:
        return f"<Partido id={self.id} nombre={self.nombre!r}>"
