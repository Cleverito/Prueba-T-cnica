"""
Service de Usuario: inicio de sesión y gestión de cuentas de testigo.

- RF-01: inicio de sesión con usuario y contraseña; devuelve un JWT.
- RF-02: el administrador crea testigos con fecha de vencimiento, la
  modifica y los revoca. Revocar = vencer la cuenta en este momento: la
  fila se conserva (la bitácora la referencia) y no vuelve a servir.
- RF-03: una cuenta vencida o revocada no inicia sesión.
- Los administradores no se crean por la API: el primero se crea con
  `python -m app.crear_admin` (ver README).
"""

from datetime import datetime

from app.models.usuario import Usuario, RolUsuario
from app.repositories.usuario_repository import UsuarioRepository
from app.repositories.bitacora_repository import BitacoraRepository
from app.security import hash_contrasena, verificar_contrasena, crear_token
from app.config import settings
from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    RecursoDuplicado,
    OperacionNoPermitida,
    NoAutenticado,
)


class UsuarioService:
    def __init__(self, repository: UsuarioRepository, bitacora: BitacoraRepository):
        self.repository = repository
        self.bitacora = bitacora
        self.db = repository.db

    # ── Sesión ──
    def iniciar_sesion(self, nombre_usuario: str, contrasena: str) -> dict:
        usuario = self.repository.obtener_por_nombre(nombre_usuario)
        # Mismo mensaje para usuario inexistente y contraseña incorrecta:
        # no se revela qué nombres de usuario existen.
        if usuario is None or not verificar_contrasena(contrasena, usuario.contrasena_hash):
            raise NoAutenticado("Usuario o contraseña incorrectos")
        if not self.repository.esta_vigente(usuario.id):
            raise NoAutenticado("La cuenta venció o fue revocada")
        return {
            "access_token": crear_token(usuario.id, usuario.rol),
            "token_type": "bearer",
            "rol": usuario.rol,
            "expira_en_minutos": settings.jwt_minutos_expiracion,
        }

    # ── Cuentas ──
    def listar_todos(self) -> list[Usuario]:
        return self.repository.listar_todos()

    def obtener_por_id(self, usuario_id: int) -> Usuario:
        usuario = self.repository.obtener_por_id(usuario_id)
        if usuario is None:
            raise RecursoNoEncontrado("Usuario", usuario_id)
        return usuario

    def _exigir_testigo(self, usuario: Usuario, accion: str) -> None:
        if usuario.rol != RolUsuario.TESTIGO:
            raise OperacionNoPermitida(
                mensaje=f"Solo se puede {accion} una cuenta de testigo",
                detalles={"usuario_id": usuario.id, "rol": usuario.rol},
            )

    def crear_testigo(self, nombre_usuario: str, contrasena: str,
                      fecha_vencimiento: datetime, admin_id: int) -> Usuario:
        if self.repository.obtener_por_nombre(nombre_usuario) is not None:
            raise RecursoDuplicado("Usuario", "nombre_usuario", nombre_usuario)
        # Si la fecha de vencimiento ya pasó, chk_usuario_vencimiento la rechaza
        # (la base compara con su propia hora de creación).
        testigo = self.repository.crear(
            nombre_usuario, hash_contrasena(contrasena), RolUsuario.TESTIGO, fecha_vencimiento
        )
        self.bitacora.registrar(admin_id, "crear", "usuario", None,
                                f"Cuenta de testigo '{nombre_usuario}' creada")
        self.db.commit()
        return testigo

    def cambiar_vencimiento(self, usuario_id: int, fecha_vencimiento: datetime,
                            admin_id: int) -> Usuario:
        testigo = self.obtener_por_id(usuario_id)
        self._exigir_testigo(testigo, "cambiar el vencimiento de")
        self.repository.actualizar_vencimiento(testigo, fecha_vencimiento)
        self.bitacora.registrar(admin_id, "modificar", "usuario", None,
                                f"Vencimiento de '{testigo.nombre_usuario}' cambiado")
        self.db.commit()
        return testigo

    def revocar(self, usuario_id: int, admin_id: int) -> Usuario:
        testigo = self.obtener_por_id(usuario_id)
        self._exigir_testigo(testigo, "revocar")
        self.repository.revocar(testigo)
        self.bitacora.registrar(admin_id, "revocar", "usuario", None,
                                f"Cuenta de testigo '{testigo.nombre_usuario}' revocada")
        self.db.commit()
        return testigo
