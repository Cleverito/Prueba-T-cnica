"""
Repository de Bitácora.

Solo inserta y consulta: no existe ningún método para modificar o borrar
registros (RN-19), y además la base lo impide con trg_bitacora_inmutable.
"""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.bitacora import Bitacora


class BitacoraRepository:
    def __init__(self, db: Session):
        self.db = db

    def registrar(
        self,
        usuario_id: int,
        accion: str,
        entidad: str,
        votacion_id: int | None = None,
        detalle: str | None = None,
    ) -> Bitacora:
        """
        Agrega el registro a la transacción en curso (flush, no commit): se
        confirma junto con la acción que describe, o no se confirma ninguna.
        """
        registro = Bitacora(
            usuario_id=usuario_id,
            accion=accion,
            entidad=entidad,
            votacion_id=votacion_id,
            detalle=detalle,
        )
        self.db.add(registro)
        self.db.flush()
        return registro

    def consultar(self, votacion_id: int | None = None, usuario: str | None = None) -> list[dict]:
        """Lee la vista vw_bitacora_detalle, del registro más reciente al más antiguo."""
        condiciones, parametros = [], {}
        if votacion_id is not None:
            condiciones.append("votacion_id = :votacion_id")
            parametros["votacion_id"] = votacion_id
        if usuario is not None:
            condiciones.append("usuario = :usuario")
            parametros["usuario"] = usuario
        where = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        filas = self.db.execute(
            text(f"SELECT * FROM vw_bitacora_detalle {where} ORDER BY fecha_hora DESC, id DESC"),
            parametros,
        ).mappings().all()
        return [dict(f) for f in filas]
