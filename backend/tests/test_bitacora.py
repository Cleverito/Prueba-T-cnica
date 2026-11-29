"""
Tests de la bitácora (RF-16, RF-17, RNF-08): cada acción administrativa
deja un registro en la misma transacción, y nada más lo hace.
"""

from sqlalchemy import text

from app.database import engine
from tests.conftest import ADMIN_USUARIO
from tests.utils import CEDULA_1, crear_votacion, cambiar_estado, crear_partido, habilitar, escenario_abierto, votar


def _registros(cliente, **filtros):
    return cliente.get("/bitacora", params=filtros).json()


def _total():
    with engine.connect() as conn:
        return conn.execute(text("SELECT count(*) FROM bitacora")).scalar()


def test_crear_votacion_queda_en_la_bitacora(client):
    votacion = crear_votacion(client, "Consejo 2026")

    registro = _registros(client)[0]
    assert registro["usuario"] == ADMIN_USUARIO
    assert registro["accion"] == "crear"
    assert registro["entidad"] == "votacion"
    assert registro["votacion_id"] == votacion["id"]
    assert "Consejo 2026" in registro["detalle"]


def test_cambio_de_estado_queda_en_la_bitacora(client):
    votacion = crear_votacion(client)
    cambiar_estado(client, votacion["id"], "abierta")

    registro = _registros(client, votacion_id=votacion["id"])[0]
    assert registro["accion"] == "cambiar_estado"
    assert "borrador -> abierta" in registro["detalle"]


def test_el_padron_no_escribe_la_cedula_en_la_bitacora(client):
    votacion = crear_votacion(client)
    habilitar(client, votacion["id"], CEDULA_1)

    registros = _registros(client, votacion_id=votacion["id"])
    assert registros[0]["entidad"] == "votante"
    assert CEDULA_1 not in str(registros)


def test_votar_no_deja_registro(client, anonimo):
    """El voto es del votante, no una acción administrativa; registrarlo permitiría correlacionarlo."""
    votacion, partido, _ = escenario_abierto(client)
    antes = _total()
    votar(anonimo, votacion["id"], CEDULA_1, partido_id=partido["id"])
    assert _total() == antes


def test_una_accion_rechazada_no_deja_registro(client):
    crear_partido(client, "Partido Verde")
    antes = _total()
    r = client.post("/partidos", json={"nombre": "Partido Verde"})  # duplicado
    assert r.status_code == 409
    assert _total() == antes


def test_testigo_consulta_la_bitacora_incluida_la_del_administrador(client, testigo):
    crear_votacion(client)
    registros = _registros(testigo, usuario=ADMIN_USUARIO)
    assert any(r["entidad"] == "votacion" for r in registros)


def test_no_existen_endpoints_para_modificar_la_bitacora():
    from app.routers.bitacora_router import router

    metodos = {m for ruta in router.routes for m in ruta.methods}
    assert metodos == {"GET"}
