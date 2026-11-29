from datetime import datetime

from sqlalchemy import String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Bitacora(Base):
    """
    Registro de auditoría de las acciones administrativas.

    Se mapea ahora para que el modelo refleje las 8 tablas; el registro
    automático de cada acción llega junto con la autenticación.

    Restricciones (database/01_ddl.sql):
    - fk_bitacora_usuario: ON DELETE RESTRICT (no se borra un usuario con actividad).
    - fk_bitacora_votacion: ON DELETE SET NULL (el registro sobrevive a la votación).
    - chk_bitacora_accion y chk_bitacora_entidad: valores permitidos.
    """

    __tablename__ = "bitacora"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuario.id"), nullable=False)
    votacion_id: Mapped[int | None] = mapped_column(
        ForeignKey("votacion.id"), nullable=True
    )
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad: Mapped[str] = mapped_column(String(30), nullable=False)
    detalle: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<Bitacora id={self.id} accion={self.accion!r} entidad={self.entidad!r}>"
