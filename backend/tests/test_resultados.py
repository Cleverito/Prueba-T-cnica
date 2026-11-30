"""Tests del endpoint de resultados (vistas vw_resultados_partido y vw_resultados_candidato)."""

from tests.utils import (
    CEDULA_1, CEDULA_2, cambiar_estado, crear_votacion, crear_partido, escenario_abierto, votar,
)

def _cerrar(client, votacion_id, desde="abierta"):
    if desde == "borrador":
        cambiar_estado(client, votacion_id, "abierta")
    cambiar_estado(client, votacion_id, "cerrada")


def test_resultados_vacios_sin_votos(client):
    votacion = crear_votacion(client)
    crear_partido(client, votacion_id=votacion["id"])
    _cerrar(client, votacion["id"], desde="borrador")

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
    _cerrar(client, votacion["id"])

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
    _cerrar(client, v1["id"])
    _cerrar(client, v2["id"])

    assert client.get(f"/resultados?votacion_id={v1['id']}").json()["total_votos"] == 2
    assert client.get(f"/resultados?votacion_id={v2['id']}").json()["total_votos"] == 1


def test_resultados_de_votacion_inexistente_da_404(client):
    r = client.get("/resultados?votacion_id=999")
    assert r.status_code == 404


def test_resultados_con_votacion_abierta_dan_409(client):
    """Nadie ve resultados antes del cierre (decisión 26)."""
    votacion, _, _ = escenario_abierto(client)
    r = client.get(f"/resultados?votacion_id={votacion['id']}")
    assert r.status_code == 409
    assert "cuando la votación se cierre" in r.json()["error"]["mensaje"]


# ── GET /resultados/ganadores (subconsulta correlacionada, P-03) ──
def test_ganadores_solo_de_votaciones_cerradas(client):
    v1, p1, _ = escenario_abierto(client, "Votación 1", "Partido Verde", cedulas=(CEDULA_1, CEDULA_2))
    p_azul = crear_partido(client, "Partido Azul", votacion_id=None)
    votar(client, v1["id"], CEDULA_1, partido_id=p1["id"])
    votar(client, v1["id"], CEDULA_2, partido_id=p1["id"])

    assert client.get("/resultados/ganadores").json() == []  # sigue abierta

    _cerrar(client, v1["id"])
    data = client.get("/resultados/ganadores").json()
    assert data == [{
        "votacion_id": v1["id"], "votacion": "Votación 1", "partido_id": p1["id"],
        "partido": "Partido Verde", "votos": 2, "empate": False,
    }]
    assert p_azul["id"] not in [g["partido_id"] for g in data]


def test_ganadores_muestra_empates(client):
    """Si dos partidos empatan en el máximo, la subconsulta devuelve los dos."""
    votacion = crear_votacion(client, "Votación empatada")
    verde = crear_partido(client, "Partido Verde", votacion_id=votacion["id"])
    rojo = crear_partido(client, "Partido Rojo", votacion_id=votacion["id"])
    crear_partido(client, "Partido Gris", votacion_id=votacion["id"])  # 0 votos: no gana
    for cedula in (CEDULA_1, CEDULA_2):
        client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": cedula})
    cambiar_estado(client, votacion["id"], "abierta")
    votar(client, votacion["id"], CEDULA_1, partido_id=verde["id"])
    votar(client, votacion["id"], CEDULA_2, partido_id=rojo["id"])
    _cerrar(client, votacion["id"])

    data = client.get("/resultados/ganadores").json()
    assert {g["partido"] for g in data} == {"Partido Verde", "Partido Rojo"}
    assert all(g["empate"] and g["votos"] == 1 for g in data)


def test_votacion_cerrada_sin_votos_no_tiene_ganador(client):
    votacion = crear_votacion(client)
    crear_partido(client, votacion_id=votacion["id"])
    _cerrar(client, votacion["id"], desde="borrador")
    assert client.get("/resultados/ganadores").json() == []


def test_testigo_consulta_ganadores(testigo):
    assert testigo.get("/resultados/ganadores").status_code == 200
