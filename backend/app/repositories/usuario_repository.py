"""
Repository de Usuario (cuentas de administrador y testigo).

Las comparaciones con "ahora" se hacen en SQL con NOW(), la misma hora con
la que la base valida chk_usuario_vencimiento y rellena fecha_creacion.
"""

from datetime import datetime

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.usuario import Usuario


class UsuarioRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar_todos(self) -> list[Usuario]:
        return self.db.query(Usuario).order_by(Usuario.id).all()

    def obtener_por_id(self, usuario_id: int) -> Usuario | None:
        return self.db.query(Usuario).filter(Usuario.id == usuario_id).first()

    def obtener_por_nombre(self, nombre_usuario: str) -> Usuario | None:
        return (
            self.db.query(Usuario).filter(Usuario.nombre_usuario == nombre_usuario).first()
        )

    def esta_vigente(self, usuario_id: int) -> bool:
        """Una cuenta está vigente si no tiene vencimiento o si este aún no llega."""
        return (
            self.db.query(Usuario.id)
            .filter(
                Usuario.id == usuario_id,
                or_(Usuario.fecha_vencimiento.is_(None), Usuario.fecha_vencimiento > func.now()),
            )
            .first()
            is not None
        )

    def crear(
        self, nombre_usuario: str, contrasena_hash: str, rol: str,
        fecha_vencimiento: datetime | None,
    ) -> Usuario:
        usuario = Usuario(
            nombre_usuario=nombre_usuario,
            contrasena_hash=contrasena_hash,
            rol=rol,
            fecha_vencimiento=fecha_vencimiento,
        )
        self.db.add(usuario)
        self.db.flush()
        self.db.refresh(usuario)
        return usuario

    def actualizar_vencimiento(self, usuario: Usuario, fecha_vencimiento: datetime) -> Usuario:
        usuario.fecha_vencimiento = fecha_vencimiento
        self.db.flush()
        return usuario

    def revocar(self, usuario: Usuario) -> Usuario:
        """La cuenta vence en este momento (hora de la base)."""
        usuario.fecha_vencimiento = func.now()
        self.db.flush()
        self.db.refresh(usuario)
        return usuario
