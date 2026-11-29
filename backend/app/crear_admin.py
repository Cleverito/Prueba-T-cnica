"""
Crea una cuenta de administrador desde la consola.

Los administradores no se crean por la API (solo los testigos), así que el
primero se crea con este comando, que pide la contraseña sin mostrarla:

    python -m app.crear_admin
    python -m app.crear_admin --usuario admin.leonardo

En Docker:

    docker exec -it electoral_backend python -m app.crear_admin
"""

import argparse
import getpass
import re
import sys

from app.database import SessionLocal
from app.models.usuario import RolUsuario
from app.repositories.usuario_repository import UsuarioRepository
from app.repositories.bitacora_repository import BitacoraRepository
from app.security import hash_contrasena

PATRON_USUARIO = re.compile(r"^[A-Za-z0-9._-]{4,50}$")  # chk_usuario_nombre_usuario
LONGITUD_MINIMA = 8


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea una cuenta de administrador.")
    parser.add_argument("--usuario", help="nombre de usuario (si no se indica, se pregunta)")
    args = parser.parse_args()

    nombre = args.usuario or input("Nombre de usuario: ").strip()
    if not PATRON_USUARIO.match(nombre):
        print("El nombre debe tener de 4 a 50 caracteres: letras, dígitos, punto, guion o guion bajo.")
        return 1

    contrasena = getpass.getpass("Contraseña: ")
    if len(contrasena) < LONGITUD_MINIMA:
        print(f"La contraseña debe tener al menos {LONGITUD_MINIMA} caracteres.")
        return 1
    if getpass.getpass("Repita la contraseña: ") != contrasena:
        print("Las contraseñas no coinciden.")
        return 1

    db = SessionLocal()
    try:
        usuarios = UsuarioRepository(db)
        if usuarios.obtener_por_nombre(nombre) is not None:
            print(f"Ya existe un usuario llamado '{nombre}'.")
            return 1
        admin = usuarios.crear(nombre, hash_contrasena(contrasena), RolUsuario.ADMINISTRADOR, None)
        BitacoraRepository(db).registrar(
            admin.id, "crear", "usuario", None, f"Administrador '{nombre}' creado desde la consola"
        )
        db.commit()
    finally:
        db.close()

    print(f"Administrador '{nombre}' creado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
