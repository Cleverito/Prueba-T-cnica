"""
Repository de Votación.

Responsabilidad única: leer y escribir votaciones, sus inscripciones de
partidos y la vista de participación. Las reglas (estados, transiciones,
qué se puede modificar en cada estado) viven en VotacionService.

Los métodos de escritura usan flush(), no commit(): el Service confirma
la transacción una sola vez, junto con el registro de la bitácora.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.votacion import Votacion
from app.models.inscripcion import Inscripcion
from app.models.voto import Voto


class VotacionRepository:
    def __init__(self, db: Session):
        self.db = db

    # ── Votación ──
    def listar_todas(self) -> list[Votacion]:
        return self.db.query(Votacion).order_by(Votacion.id).all()

    def obtener_por_id(self, votacion_id: int) -> Votacion | None:
        return self.db.query(Votacion).filter(Votacion.id == votacion_id).first()

    def obtener_por_nombre(self, nombre: str) -> Votacion | None:
        return self.db.query(Votacion).filter(Votacion.nombre == nombre).first()

    def crear(self, nombre: str, fecha_inicio, fecha_cierre) -> Votacion:
        votacion = Votacion(nombre=nombre, fecha_inicio=fecha_inicio, fecha_cierre=fecha_cierre)
        self.db.add(votacion)
        self.db.flush()
        self.db.refresh(votacion)
        return votacion

    def actualizar(self, votacion: Votacion, nombre: str, fecha_inicio, fecha_cierre) -> Votacion:
        votacion.nombre = nombre
        votacion.fecha_inicio = fecha_inicio
        votacion.fecha_cierre = fecha_cierre
        self.db.flush()
        self.db.refresh(votacion)
        return votacion

    def cambiar_estado(self, votacion: Votacion, estado: str) -> Votacion:
        votacion.estado = estado
        self.db.flush()
        self.db.refresh(votacion)
        return votacion

    def tiene_votos(self, votacion_id: int) -> bool:
        return (
            self.db.query(Voto.id).filter(Voto.votacion_id == votacion_id).first()
            is not None
        )

    def eliminar(self, votacion: Votacion) -> None:
        """
        La base borra en cascada inscripciones, candidatos y padrón
        (ON DELETE CASCADE) y deja la bitácora con votacion_id en NULL.
        Si hubiera votos, fk_voto_inscripcion (RESTRICT) rechaza el borrado.
        """
        self.db.delete(votacion)
        self.db.flush()

    # ── Inscripción de partidos ──
    def listar_inscripciones(self, votacion_id: int) -> list[Inscripcion]:
        return (
            self.db.query(Inscripcion)
            .filter(Inscripcion.votacion_id == votacion_id)
            .order_by(Inscripcion.partido_id)
            .all()
        )

    def obtener_inscripcion(self, votacion_id: int, partido_id: int) -> Inscripcion | None:
        return self.db.get(Inscripcion, (votacion_id, partido_id))

    def inscribir(self, votacion_id: int, partido_id: int) -> Inscripcion:
        inscripcion = Inscripcion(votacion_id=votacion_id, partido_id=partido_id)
        self.db.add(inscripcion)
        self.db.flush()
        self.db.refresh(inscripcion)
        return inscripcion

    def retirar_inscripcion(self, inscripcion: Inscripcion) -> None:
        """Los candidatos del partido en esa votación salen en cascada."""
        self.db.delete(inscripcion)
        self.db.flush()

    # ── Participación (vista) ──
    def participacion(self, votacion_id: int) -> dict | None:
        fila = self.db.execute(
            text("SELECT * FROM vw_participacion WHERE votacion_id = :id"),
            {"id": votacion_id},
        ).mappings().first()
        return dict(fila) if fila else None
