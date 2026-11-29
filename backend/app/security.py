"""
Utilidades de seguridad: hash de contraseñas y tokens JWT.

- Contraseñas: Argon2id con pwdlib (PasswordHash.recommended()), el
  algoritmo que recomiendan OWASP y la documentación de FastAPI. En la
  base solo se guarda el hash (chk_usuario_hash, RNF-03).
- Tokens: JWT firmados con la clave de JWT_SECRET_KEY, con expiración
  configurable (por defecto 60 minutos). El token lleva el id del usuario
  (sub) y su rol; en cada solicitud se vuelve a consultar el usuario para
  que una cuenta revocada deje de funcionar aunque su token no haya vencido.
"""

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

_hasher = PasswordHash.recommended()


def hash_contrasena(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    try:
        return _hasher.verify(contrasena, hash_guardado)
    except Exception:
        # Un hash con formato desconocido (p. ej. de los datos de prueba) no valida.
        return False


def crear_token(usuario_id: int, rol: str, minutos: int | None = None) -> str:
    minutos = settings.jwt_minutos_expiracion if minutos is None else minutos
    ahora = datetime.now(timezone.utc)
    datos = {
        "sub": str(usuario_id),
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(minutes=minutos),
    }
    return jwt.encode(datos, settings.jwt_secret_key, algorithm=settings.jwt_algoritmo)


def leer_token(token: str) -> dict:
    """Devuelve el contenido del token. Lanza jwt.InvalidTokenError si es inválido o expiró."""
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algoritmo])
