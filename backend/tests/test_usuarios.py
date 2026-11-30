"""Tests de la gestión de cuentas de testigo (RF-02, RF-03, RNF-03)."""

from sqlalchemy import text

from app.database import engine
from tests.conftest import TESTIGO_USUARIO, TESTIGO_CONTRASENA, cliente_con_token

FUTURO = "2099-12-31T23:59:00"


def _crear_testigo(client, nombre="testigo.ana", contrasena="clave-segura-1", vence=FUTURO):
    return client.post(
        "/usuarios/testigos",
        json={"nombre_usuario": nombre, "contrasena": contrasena, "fecha_vencimiento": vence},
    )


def _login(cliente, nombre, contrasena):
    return cliente.post("/auth/token", data={"username": nombre, "password": contrasena})


def test_crear_testigo_guarda_solo_el_hash(client):
    r = _crear_testigo(client)
    assert r.status_code == 201
    data = r.json()
    assert data["rol"] == "testigo"
    assert "contrasena" not in str(data)

    with engine.connect() as conn:
        guardado = conn.execute(
            text("SELECT contrasena_hash FROM usuario WHERE nombre_usuario = 'testigo.ana'")
        ).scalar()
    assert guardado.startswith("$argon2id$")
    assert "clave-segura-1" not in guardado


def test_testigo_creado_puede_iniciar_sesion(client):
    _crear_testigo(client)
    r = _login(client, "testigo.ana", "clave-segura-1")
    assert r.status_code == 200
    assert r.json()["rol"] == "testigo"


def test_nombre_de_usuario_duplicado_falla(client):
    _crear_testigo(client)
    assert _crear_testigo(client).status_code == 409


def test_contrasena_corta_o_nombre_invalido_fallan(client):
    assert _crear_testigo(client, contrasena="corta").status_code == 422
    assert _crear_testigo(client, nombre="con espacio").status_code == 422


def test_vencimiento_en_el_pasado_lo_rechaza_la_base(client):
    """chk_usuario_vencimiento: el testigo debe vencer después de creado."""
    r = _crear_testigo(client, vence="2020-01-01T00:00:00")
    assert r.status_code == 400
    assert r.json()["error"]["detalles"]["restriccion"] == "chk_usuario_vencimiento"


def test_revocar_testigo_bloquea_el_inicio_de_sesion_y_su_token(client, testigo):
    """RF-03: la cuenta revocada no inicia sesión y su token deja de servir."""
    assert testigo.get("/partidos").status_code == 200
    id_testigo = client.get("/usuarios").json()[-1]["id"]

    r = client.delete(f"/usuarios/{id_testigo}")
    assert r.status_code == 200

    assert testigo.get("/partidos").status_code == 401
    assert _login(client, TESTIGO_USUARIO, TESTIGO_CONTRASENA).status_code == 401


def test_no_se_revoca_un_administrador(client):
    r = client.delete("/usuarios/1")
    assert r.status_code == 409


def test_cambiar_vencimiento_de_testigo(client):
    testigo = _crear_testigo(client).json()
    r = client.put(f"/usuarios/{testigo['id']}",
                   json={"fecha_vencimiento": "2098-06-30T12:00:00"})
    assert r.status_code == 200
    assert r.json()["fecha_vencimiento"].startswith("2098-06-30")


def test_listado_de_usuarios_no_incluye_hashes(client, testigo):
    r = client.get("/usuarios")
    assert r.status_code == 200
    assert len(r.json()) == 2
    assert "argon2" not in str(r.json())


def test_testigo_vencido_no_inicia_sesion(client):
    """Una cuenta cuyo vencimiento ya pasó se rechaza igual que una revocada."""
    testigo = _crear_testigo(client).json()
    client.delete(f"/usuarios/{testigo['id']}")
    assert _login(cliente_con_token(None), "testigo.ana", "clave-segura-1").status_code == 401


def test_obtener_usuario_por_id(client):
    testigo = _crear_testigo(client).json()
    r = client.get(f"/usuarios/{testigo['id']}")
    assert r.status_code == 200
    assert r.json()["nombre_usuario"] == "testigo.ana"
    assert "contrasena_hash" not in r.json()


def test_usuario_inexistente_da_404(client):
    assert client.get("/usuarios/999").status_code == 404
    assert client.put("/usuarios/999", json={"fecha_vencimiento": "2098-01-01T00:00:00"}).status_code == 404
    assert client.delete("/usuarios/999").status_code == 404


def test_revocar_es_eliminacion_logica(client):
    """DELETE no borra la fila: la cuenta queda listada con su vencimiento en el pasado."""
    testigo = _crear_testigo(client).json()
    assert client.delete(f"/usuarios/{testigo['id']}").json()["mensaje"] == "Cuenta de testigo revocada"
    r = client.get(f"/usuarios/{testigo['id']}")
    assert r.status_code == 200
