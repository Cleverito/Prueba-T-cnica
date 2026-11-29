"""Tests del endpoint de resultados (vistas vw_resultados_partido y vw_resultados_candidato)."""

from tests.utils import CEDULA_1, CEDULA_2, crear_votacion, crear_partido, escenario_abierto, votar


def test_resultados_vacios_sin_votos(client):
    votacion = crear_votacion(client)
    crear_partido(client, votacion_id=votacion["id"])

    r = client.get(f"/resultados?votacion_id={votacion['id']}")
    assert r.status_code == 200
    data = r.json()
    assert data["total_votos"] == 0
    # El partido inscrito aparece con 0 votos (la vista parte de inscripcion)
    assert data["por_partido"][0]["votos_totales"] == 0


def test_resultados_separan_votos_directos_de_candidatos(client):
    """
    Caso central del diseño de /resultados: un partido puede acumular
    votos tanto de sus candidatos como de votos directos (sin
    candidato), y el endpoint debe reportar ambos correctamente.
    """
    votacion, partido, candidato = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, candidato_id=candidato["id"])
    votar(client, votacion["id"], CEDULA_2, partido_id=partido["id"])

    data = client.get(f"/resultados?votacion_id={votacion['id']}").json()

    assert data["total_votos"] == 2
    resultado_partido = data["por_partido"][0]
    assert resultado_partido["votos_totales"] == 2
    assert resultado_partido["votos_directos_partido"] == 1
    assert resultado_partido["candidatos"][0]["votos"] == 1


def test_resultados_son_independientes_por_votacion(client):
    """Objetivo 2: cada votación tiene su propio conteo."""
    v1, p1, _ = escenario_abierto(client, "Votación 1", "Partido Verde", cedulas=(CEDULA_1, CEDULA_2))
    v2, p2, _ = escenario_abierto(client, "Votación 2", "Partido Azul", cedulas=(CEDULA_1,))
    votar(client, v1["id"], CEDULA_1, partido_id=p1["id"])
    votar(client, v1["id"], CEDULA_2, partido_id=p1["id"])
    votar(client, v2["id"], CEDULA_1, partido_id=p2["id"])

    assert client.get(f"/resultados?votacion_id={v1['id']}").json()["total_votos"] == 2
    assert client.get(f"/resultados?votacion_id={v2['id']}").json()["total_votos"] == 1


def test_resultados_de_votacion_inexistente_da_404(client):
    r = client.get("/resultados?votacion_id=999")
    assert r.status_code == 404
