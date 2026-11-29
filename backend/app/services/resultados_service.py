"""
Service de Resultados.

No corresponde a una tabla propia: lee las vistas vw_resultados_partido y
vw_resultados_candidato (database/02_vistas.sql), que hacen el conteo con
GROUP BY/COUNT dentro de PostgreSQL. Así el cálculo vive en un solo lugar
y la API y las consultas del curso usan exactamente la misma definición.

RF-14: el testigo solo ve los resultados de una votación cerrada; el
administrador los ve en cualquier estado.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.usuario import Usuario, RolUsuario
from app.models.votacion import EstadoVotacion
from app.repositories.votacion_repository import VotacionRepository
from app.exceptions.dominio_exceptions import RecursoNoEncontrado, AccesoDenegado


class ResultadosService:
    def __init__(self, db: Session):
        self.db = db
        self.votacion_repository = VotacionRepository(db)

    def calcular(self, votacion_id: int, usuario: Usuario) -> dict:
        votacion = self.votacion_repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        if usuario.rol == RolUsuario.TESTIGO and votacion.estado != EstadoVotacion.CERRADA:
            raise AccesoDenegado(
                f"Los resultados de '{votacion.nombre}' estarán disponibles cuando la votación se cierre"
            )

        partidos = self.db.execute(
            text(
                "SELECT partido_id, partido, votos FROM vw_resultados_partido "
                "WHERE votacion_id = :id ORDER BY partido_id"
            ),
            {"id": votacion_id},
        ).mappings().all()

        candidatos = self.db.execute(
            text(
                "SELECT partido_id, candidato_id, candidato, numero, votos "
                "FROM vw_resultados_candidato WHERE votacion_id = :id "
                "ORDER BY partido_id, numero"
            ),
            {"id": votacion_id},
        ).mappings().all()

        por_partido = []
        for p in partidos:
            detalle = [
                {
                    "candidato_id": c["candidato_id"],
                    "candidato_nombre": c["candidato"],
                    "numero": c["numero"],
                    "votos": c["votos"],
                }
                for c in candidatos
                if c["partido_id"] == p["partido_id"]
            ]
            votos_candidatos = sum(c["votos"] for c in detalle)
            por_partido.append(
                {
                    "partido_id": p["partido_id"],
                    "partido_nombre": p["partido"],
                    "votos_totales": p["votos"],
                    "votos_directos_partido": p["votos"] - votos_candidatos,
                    "candidatos": detalle,
                }
            )

        return {
            "votacion_id": votacion.id,
            "votacion": votacion.nombre,
            "estado": votacion.estado,
            "total_votos": sum(p["votos_totales"] for p in por_partido),
            "por_partido": por_partido,
        }
