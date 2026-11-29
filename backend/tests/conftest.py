"""
Fixtures compartidos para todos los tests.

Decisión técnica: los tests corren contra PostgreSQL real, no SQLite.
El esquema vive en database/01_ddl.sql y database/02_vistas.sql (FK
compuestas, CHECK con expresiones regulares, vistas), y SQLite no puede
reproducirlo. Probar contra el mismo motor y el mismo DDL que usa la
aplicación es justamente lo que permite verificar las restricciones.

- La base de pruebas se indica en TEST_DATABASE_URL (ver .env.example).
  Si no existe, se crea. Su contenido se borra en cada ejecución.
- El DDL y las vistas se cargan una vez por sesión de pytest.
- Antes de cada test se vacían las 8 tablas (TRUNCATE ... RESTART IDENTITY)
  y se crea el administrador de pruebas (id 1).
- `client` actúa como ese administrador; `anonimo` no envía token (votante)
  y `testigo` inicia sesión con una cuenta de testigo vigente.

DATABASE_URL se fija ANTES de importar app.*, porque app.database crea su
engine en el momento de ser importado.
"""

import os
from pathlib import Path

import psycopg2
import pytest
from psycopg2 import sql
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://electoral_user:electoral_pass@localhost:5432/electoral_test",
)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET_KEY", "clave-solo-para-pruebas-no-usar-en-produccion")

# En Docker, database/ se monta junto al backend; en local está un nivel arriba.
_CANDIDATOS_DIR = [
    Path(__file__).resolve().parents[2] / "database",
    Path("/database"),
]
DATABASE_DIR = next((d for d in _CANDIDATOS_DIR if (d / "01_ddl.sql").exists()), None)

TABLAS = "bitacora, voto, votante, candidato, inscripcion, usuario, partido, votacion"

ADMIN_USUARIO = "admin.pruebas"
ADMIN_CONTRASENA = "clave-admin-123"
TESTIGO_USUARIO = "testigo.pruebas"
TESTIGO_CONTRASENA = "clave-testigo-123"


def _conectar(url, dbname=None):
    u = make_url(url)
    return psycopg2.connect(
        host=u.host, port=u.port or 5432, user=u.username,
        password=u.password, dbname=dbname or u.database,
    )


def _crear_base_si_no_existe(url):
    nombre = make_url(url).database
    conn = _conectar(url, dbname="postgres")
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (nombre,))
        if cur.fetchone() is None:
            cur.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8'").format(sql.Identifier(nombre)))
    conn.close()


@pytest.fixture(scope="session", autouse=True)
def esquema():
    """Carga database/01_ddl.sql y database/02_vistas.sql en la base de pruebas."""
    if DATABASE_DIR is None:
        pytest.exit("No se encontró la carpeta database/ con 01_ddl.sql", returncode=1)
    _crear_base_si_no_existe(TEST_DATABASE_URL)
    conn = _conectar(TEST_DATABASE_URL)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SET client_min_messages TO WARNING")
        for archivo in ("01_ddl.sql", "02_vistas.sql"):
            cur.execute((DATABASE_DIR / archivo).read_text(encoding="utf-8"))
    conn.close()
    yield


# Ahora sí, importar la app: usará TEST_DATABASE_URL
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.main import app  # noqa: E402
from app.database import engine  # noqa: E402
from app.security import hash_contrasena, crear_token  # noqa: E402

# Argon2 es lento a propósito: el hash del administrador se calcula una sola vez.
_HASH_ADMIN = hash_contrasena(ADMIN_CONTRASENA)


def preparar_base():
    """Vacía las tablas y crea el administrador de pruebas (queda con id 1)."""
    with engine.begin() as conn:
        conn.exec_driver_sql(f"TRUNCATE {TABLAS} RESTART IDENTITY CASCADE")
        conn.execute(
            text("INSERT INTO usuario (nombre_usuario, contrasena_hash, rol) "
                 "VALUES (:u, :h, 'administrador')"),
            {"u": ADMIN_USUARIO, "h": _HASH_ADMIN},
        )


def cliente_con_token(token: str | None) -> TestClient:
    c = TestClient(app)
    if token:
        c.headers["Authorization"] = f"Bearer {token}"
    return c


@pytest.fixture()
def client():
    """TestClient del administrador, con la base vacía antes de CADA test."""
    preparar_base()
    os.makedirs("static/logos", exist_ok=True)
    with cliente_con_token(crear_token(1, "administrador")) as test_client:
        yield test_client


@pytest.fixture()
def anonimo(client):
    """Sin token: lo que puede hacer un votante, que no tiene cuenta."""
    with cliente_con_token(None) as c:
        yield c


@pytest.fixture()
def testigo(client):
    """Testigo vigente creado por el administrador, con sesión iniciada por /auth/token."""
    r = client.post(
        "/usuarios/testigos",
        json={"nombre_usuario": TESTIGO_USUARIO, "contrasena": TESTIGO_CONTRASENA,
              "fecha_vencimiento": "2099-12-31T23:59:00"},
    )
    assert r.status_code == 201, r.text
    token = client.post(
        "/auth/token", data={"username": TESTIGO_USUARIO, "password": TESTIGO_CONTRASENA}
    ).json()["access_token"]
    with cliente_con_token(token) as c:
        yield c
