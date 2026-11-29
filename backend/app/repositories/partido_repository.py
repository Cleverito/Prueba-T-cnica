"""
Repository de Partido.

Responsabilidad única: leer y escribir partidos en la base de datos.
NO contiene reglas de negocio (eso vive en PartidoService). Por ejemplo,
este repository no decide si un nombre duplicado es un error: solo
intenta el INSERT y deja que la capa de Service interprete el resultado.
"""

from sqlalchemy.orm import Session

from app.models.partido import Partido
from app.models.inscripcion import Inscripcion


class PartidoRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar_todos(self) -> list[Partido]:
        return self.db.query(Partido).order_by(Partido.id).all()

    def obtener_por_id(self, partido_id: int) -> Partido | None:
        return self.db.query(Partido).filter(Partido.id == partido_id).first()

    def obtener_por_nombre(self, nombre: str) -> Partido | None:
        return self.db.query(Partido).filter(Partido.nombre == nombre).first()

    def crear(self, nombre: str, logo_url: str | None = None) -> Partido:
        partido = Partido(nombre=nombre, logo_url=logo_url)
        self.db.add(partido)
        self.db.commit()
        self.db.refresh(partido)
        return partido

    def actualizar(self, partido: Partido, nombre: str) -> Partido:
        partido.nombre = nombre
        self.db.commit()
        self.db.refresh(partido)
        return partido

    def actualizar_logo(self, partido: Partido, logo_url: str) -> Partido:
        partido.logo_url = logo_url
        self.db.commit()
        self.db.refresh(partido)
        return partido

    def esta_inscrito(self, partido_id: int) -> bool:
        """
        Verifica si el partido está inscrito en alguna votación ANTES de
        intentar borrar. Así el Service lanza una excepción de dominio clara
        en vez de depender del error de fk_inscripcion_partido (RESTRICT).
        """
        return (
            self.db.query(Inscripcion)
            .filter(Inscripcion.partido_id == partido_id)
            .first()
            is not None
        )

    def eliminar(self, partido: Partido) -> None:
        self.db.delete(partido)
        self.db.commit()
