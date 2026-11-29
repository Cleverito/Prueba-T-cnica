from datetime import datetime

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RolUsuario:
    """Roles posibles de un usuario (chk_usuario_rol)."""
    ADMINISTRADOR = "administrador"
    TESTIGO = "testigo"

    TODOS = (ADMINISTRADOR, TESTIGO)


class Usuario(Base):
    """
    Cuenta de administrador o de testigo.

    Se mapea ahora para que el modelo refleje las 8 tablas; la autenticación
    con JWT y la gestión de cuentas llegan en la siguiente etapa.

    Restricciones (database/01_ddl.sql):
    - uq_usuario_nombre_usuario y chk_usuario_nombre_usuario (4 a 50
      caracteres: letras, dígitos, punto, guion y guion bajo).
    - chk_usuario_hash: se guarda solo el hash de la contraseña.
    - chk_usuario_vencimiento: el testigo vence después de creado; el
      administrador no vence.
    """

    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre_usuario: Mapped[str] = mapped_column(String(50), nullable=False)
    contrasena_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(15), nullable=False)
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    fecha_vencimiento: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<Usuario id={self.id} nombre_usuario={self.nombre_usuario!r} rol={self.rol!r}>"
