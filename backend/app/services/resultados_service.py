"""
Service de Resultados.

No corresponde a una tabla propia: lee las vistas vw_resultados_partido y
vw_resultados_candidato (sql/02_vistas.sql), que hacen el conteo con
GROUP BY/COUNT dentro de PostgreSQL. Así el cálculo vive en un solo lugar
y la API y las consultas del curso usan exactamente la misma definición.

RF-14 (ampliado): nadie, ni el testigo ni el administrador, ve resultados
antes del cierre, como en una elección real. Si el administrador viera
resultados parciales y además el padrón con sus estados, podría cruzar "esta
cédula acaba de votar" con "este partido sumó un voto" y romper el secreto
del voto (docs/decisiones_diseno.md, punto 26).
"""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.usuario import Usuario
from app.models.votacion import EstadoVotacion
from app.repositories.votacion_repository import VotacionRepository
from app.exceptions.dominio_exceptions import RecursoNoEncontrado, OperacionNoPermitida


# ---------------------------------------------------------------------
# SUBCONSULTA (R3): partido ganador de cada votación cerrada (pregunta P-03).
# Usada en GET /resultados/ganadores. La misma consulta, comentada, está en
# sql/04_consultas.sql para ejecutarla en pgAdmin.
#
# Para cada fila de vw_resultados_partido (votos por partido en cada
# votación), la subconsulta correlacionada del WHERE calcula el máximo de
# votos de ESA votación (r2.votacion_id = r.votacion_id), y la fila se queda
# solo si su partido alcanzó ese máximo. Si dos partidos empatan en el
# máximo, salen los dos. Solo votaciones cerradas (RF-14) y con votos > 0:
# una votación cerrada sin votos no tiene ganador.
# ---------------------------------------------------------------------
SQL_GANADORES = """
    SELECT r.votacion_id, r.votacion, r.partido_id, r.partido, r.votos
    FROM vw_resultados_partido r
    WHERE r.estado = 'cerrada'
      AND r.votos > 0
      AND r.votos = (SELECT MAX(r2.votos)
                     FROM vw_resultados_partido r2
                     WHERE r2.votacion_id = r.votacion_id)
    ORDER BY r.votacion_id, r.partido
"""


class ResultadosService:
    def __init__(self, db: Session):
        self.db = db
        self.votacion_repository = VotacionRepository(db)

    def calcular(self, votacion_id: int, usuario: Usuario) -> dict:
        votacion = self.votacion_repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        if votacion.estado != EstadoVotacion.CERRADA:
            raise OperacionNoPermitida(
                mensaje=f"Los resultados de '{votacion.nombre}' estarán disponibles cuando la votación se cierre",
                detalles={"votacion_id": votacion_id, "estado": votacion.estado},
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

    def ganadores(self) -> list[dict]:
        """Partido(s) con más votos en cada votación cerrada; marca los empates."""
        filas = self.db.execute(text(SQL_GANADORES)).mappings().all()
        por_votacion: dict[int, int] = {}
        for f in filas:
            por_votacion[f["votacion_id"]] = por_votacion.get(f["votacion_id"], 0) + 1
        return [
            {**dict(f), "empate": por_votacion[f["votacion_id"]] > 1}
            for f in filas
        ]
