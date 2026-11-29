"""
Dependencias de autenticación y autorización (RF-01, RF-18, RNF-04).

- requiere_usuario: cualquier cuenta vigente (administrador o testigo).
  Se usa en las consultas.
- requiere_admin: solo administrador. Se usa en toda creación,
  modificación o eliminación.
El votante no tiene cuenta: verificar su cédula, votar y ver el tarjetón
de las votaciones abiertas son endpoints públicos.

Sin token o con un token inválido/vencido -> 401. Con token válido pero
sin el rol necesario -> 403.
"""

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usuario import Usuario, RolUsuario
from app.repositories.usuario_repository import UsuarioRepository
from app.exceptions.dominio_exceptions import NoAutenticado, AccesoDenegado

# auto_error=False: si falta el token, respondemos con el formato de error
# propio del proyecto en vez del error genérico de FastAPI.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def get_usuario_actual(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if not token:
        raise NoAutenticado()

    from app.security import leer_token

    try:
        datos = leer_token(token)
        usuario_id = int(datos["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise NoAutenticado("El token no es válido o ya expiró")

    repositorio = UsuarioRepository(db)
    usuario = repositorio.obtener_por_id(usuario_id)
    if usuario is None or not repositorio.esta_vigente(usuario.id):
        raise NoAutenticado("La cuenta no existe, venció o fue revocada")
    return usuario


def requiere_usuario(usuario: Usuario = Depends(get_usuario_actual)) -> Usuario:
    return usuario


def requiere_admin(usuario: Usuario = Depends(get_usuario_actual)) -> Usuario:
    if usuario.rol != RolUsuario.ADMINISTRADOR:
        raise AccesoDenegado("Solo un administrador puede realizar esta operación")
    return usuario
