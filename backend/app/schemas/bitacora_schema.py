from datetime import datetime

from pydantic import BaseModel


class BitacoraRegistro(BaseModel):
    """Un registro de la vista vw_bitacora_detalle."""
    id: int
    fecha_hora: datetime
    usuario: str
    rol: str
    accion: str
    entidad: str
    votacion_id: int | None = None
    votacion: str | None = None
    detalle: str | None = None
