"""Tests de la verificación de cédula antes de votar (RN-13)."""

from tests.utils import CEDULA_1, crear_votacion, habilitar, escenario_abierto, votar


def _verificar(client, votacion_id, cedula):
    return client.post("/votantes/verificar", json={"votacion_id": votacion_id, "cedula": cedula})


def test_cedula_habilitada_con_votacion_abierta_puede_votar(client):
    votacion, _, _ = escenario_abierto(client)

    r = _verificar(client, votacion["id"], CEDULA_1)
    assert r.status_code == 200
    assert r.json()["puede_votar"] is True


def test_cedula_que_no_esta_en_el_padron_no_puede_votar(client):
    votacion, _, _ = escenario_abierto(client)

    r = _verificar(client, votacion["id"], "9999999999")
    assert r.status_code == 200
    assert r.json()["puede_votar"] is False


def test_verificar_no_registra_la_cedula(client):
    """A diferencia de la versión anterior, verificar ya no agrega la cédula al padrón."""
    votacion, _, _ = escenario_abierto(client)
    _verificar(client, votacion["id"], "9999999999")

    r = client.get(f"/votaciones/{votacion['id']}/participacion")
    assert r.json()["habilitados"] == 2


def test_cedula_que_ya_voto_no_puede_votar(client):
    votacion, partido, _ = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    r = _verificar(client, votacion["id"], CEDULA_1)
    assert r.json()["puede_votar"] is False


def test_no_se_puede_votar_si_la_votacion_no_esta_abierta(client):
    votacion = crear_votacion(client)  # borrador
    habilitar(client, votacion["id"], CEDULA_1)

    r = _verificar(client, votacion["id"], CEDULA_1)
    assert r.json()["puede_votar"] is False
    assert "no está abierta" in r.json()["mensaje"]


def test_verificar_en_votacion_inexistente_da_404(client):
    r = _verificar(client, 999, CEDULA_1)
    assert r.status_code == 404


def test_no_existe_endpoint_para_listar_votantes():
    """
    Verificación estructural: nunca debe existir un GET que liste
    todas las cédulas (eso comprometería el secreto del voto).
    """
    from app.routers.votante_router import router

    rutas = [route.path for route in router.routes]
    assert "" not in rutas  # No hay GET /votantes (listado completo)
    assert "/{cedula}" not in rutas  # No hay GET /votantes/{cedula}
