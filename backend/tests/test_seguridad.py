"""
Tests de autenticación y autorización (RF-01, RF-14, RF-18, RNF-03, RNF-04).

Matriz de acceso:
- Sin token (votante): tarjetón, verificar cédula y votar. Nada más.
- Testigo: todas las consultas; ninguna escritura (403).
- Administrador: todo.
"""

import pytest
from fastapi.routing import APIRoute

from app.main import app
from app.security import crear_token
from tests.conftest import ADMIN_USUARIO, ADMIN_CONTRASENA, cliente_con_token
from tests.utils import CEDULA_1, crear_votacion, cambiar_estado, escenario_abierto, votar

# Escrituras que no requieren cuenta: las del votante y el inicio de sesión.
ESCRITURAS_PUBLICAS = {("POST", "/votos"), ("POST", "/votantes/verificar"), ("POST", "/auth/token")}
CONSULTAS_PUBLICAS = {("GET", "/tarjeton"), ("GET", "/health")}


def _rutas(metodos):
    for ruta in app.routes:
        if not isinstance(ruta, APIRoute):
            continue
        for metodo in ruta.methods & metodos:
            yield metodo, ruta.path


def _url(path):
    return path.replace("{votacion_id}", "1").replace("{partido_id}", "1") \
               .replace("{candidato_id}", "1").replace("{usuario_id}", "1") \
               .replace("{cedula}", "1012345678")


ESCRITURAS = sorted(set(_rutas({"POST", "PUT", "PATCH", "DELETE"})) - ESCRITURAS_PUBLICAS)
CONSULTAS = sorted(set(_rutas({"GET"})) - CONSULTAS_PUBLICAS)


# ── Inicio de sesión ──
def test_inicio_de_sesion_devuelve_token(anonimo):
    r = anonimo.post("/auth/token", data={"username": ADMIN_USUARIO, "password": ADMIN_CONTRASENA})
    assert r.status_code == 200
    data = r.json()
    assert data["token_type"] == "bearer"
    assert data["rol"] == "administrador"
    assert data["expira_en_minutos"] == 60

    yo = cliente_con_token(data["access_token"]).get("/auth/yo").json()
    assert yo["nombre_usuario"] == ADMIN_USUARIO
    assert "contrasena_hash" not in yo


def test_contrasena_incorrecta_y_usuario_inexistente_dan_el_mismo_401(anonimo):
    r1 = anonimo.post("/auth/token", data={"username": ADMIN_USUARIO, "password": "otra-clave"})
    r2 = anonimo.post("/auth/token", data={"username": "no.existe", "password": "otra-clave"})
    assert r1.status_code == r2.status_code == 401
    assert r1.json() == r2.json()  # no revela qué usuarios existen
    assert r1.headers["WWW-Authenticate"] == "Bearer"


def test_token_invalido_o_expirado_da_401(client):
    invalido = cliente_con_token("no-es-un-jwt")
    expirado = cliente_con_token(crear_token(1, "administrador", minutos=-1))
    assert invalido.get("/partidos").status_code == 401
    assert expirado.get("/partidos").status_code == 401


# ── Matriz de permisos (RNF-04) ──
@pytest.mark.parametrize("metodo,path", ESCRITURAS)
def test_escrituras_sin_token_dan_401(anonimo, metodo, path):
    r = anonimo.request(metodo, _url(path))
    assert r.status_code == 401, f"{metodo} {path}"


@pytest.mark.parametrize("metodo,path", ESCRITURAS)
def test_escrituras_con_token_de_testigo_dan_403(testigo, metodo, path):
    r = testigo.request(metodo, _url(path))
    assert r.status_code == 403, f"{metodo} {path}"


@pytest.mark.parametrize("metodo,path", CONSULTAS)
def test_consultas_sin_token_dan_401(anonimo, metodo, path):
    r = anonimo.request(metodo, _url(path))
    assert r.status_code == 401, f"{metodo} {path}"


def test_testigo_puede_consultar(client, testigo):
    votacion = crear_votacion(client)
    for url in ("/votaciones", f"/votaciones/{votacion['id']}", "/partidos", "/candidatos",
                f"/votaciones/{votacion['id']}/participacion", "/bitacora"):
        assert testigo.get(url).status_code == 200, url


def test_votante_sin_cuenta_puede_ver_el_tarjeton_verificar_y_votar(client, anonimo):
    votacion, partido, _ = escenario_abierto(client)

    assert anonimo.get("/tarjeton").status_code == 200
    r = anonimo.post("/votantes/verificar", json={"votacion_id": votacion["id"], "cedula": CEDULA_1})
    assert r.json()["puede_votar"] is True
    assert votar(anonimo, votacion["id"], CEDULA_1, partido_id=partido["id"]).status_code == 201


# ── RF-14: resultados solo con la votación cerrada, para todos los roles ──
def test_nadie_ve_resultados_antes_del_cierre(client, testigo):
    """
    Ni el testigo ni el administrador ven resultados con la votación abierta:
    así nadie puede cruzar el padrón (quién votó) con resultados que cambian
    voto a voto (docs/decisiones_diseno.md, punto 26).
    """
    votacion, _, _ = escenario_abierto(client)
    url = f"/resultados?votacion_id={votacion['id']}"

    assert testigo.get(url).status_code == 409
    assert client.get(url).status_code == 409

    cambiar_estado(client, votacion["id"], "cerrada")
    assert testigo.get(url).status_code == 200
    assert client.get(url).status_code == 200


def test_testigo_no_consulta_el_padron(client, testigo):
    """El padrón (cédulas y estado) es solo del administrador; el testigo ve conteos."""
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": CEDULA_1})
    assert testigo.get(f"/votaciones/{votacion['id']}/votantes").status_code == 403
    assert testigo.get(f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}").status_code == 403
    assert testigo.get(f"/votaciones/{votacion['id']}/participacion").status_code == 200
