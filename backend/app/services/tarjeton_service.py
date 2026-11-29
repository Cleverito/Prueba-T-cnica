"""
Service del tarjetón (RF-09).

Lee la vista vw_oferta_electoral: partidos inscritos y candidatos de las
votaciones ABIERTAS. Es lo único que un votante sin cuenta puede consultar
además de verificar su cédula y votar. No toca votos ni padrón. También es
la fuente de datos prevista para la guía de flujo guiado del votante.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session


class TarjetonService:
    def __init__(self, db: Session):
        self.db = db

    def obtener(self, votacion_id: int | None = None) -> list[dict]:
        filtro = "WHERE votacion_id = :id" if votacion_id is not None else ""
        filas = self.db.execute(
            text(
                f"SELECT * FROM vw_oferta_electoral {filtro} "
                "ORDER BY votacion_id, partido_id, numero"
            ),
            {"id": votacion_id} if votacion_id is not None else {},
        ).mappings().all()

        votaciones: dict[int, dict] = {}
        for f in filas:
            v = votaciones.setdefault(f["votacion_id"], {
                "votacion_id": f["votacion_id"],
                "votacion": f["votacion"],
                "fecha_cierre": f["fecha_cierre"],
                "partidos": {},
            })
            p = v["partidos"].setdefault(f["partido_id"], {
                "partido_id": f["partido_id"],
                "partido": f["partido"],
                "logo_url": f["logo_url"],
                "candidatos": [],
            })
            if f["candidato_id"] is not None:
                p["candidatos"].append({
                    "candidato_id": f["candidato_id"],
                    "numero": f["numero"],
                    "nombre": f["candidato"],
                })

        return [
            {**v, "partidos": list(v["partidos"].values())}
            for v in votaciones.values()
        ]
