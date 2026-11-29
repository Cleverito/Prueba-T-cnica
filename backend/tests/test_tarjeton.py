"""Tests del tarjetón público (RF-09, vista vw_oferta_electoral)."""

from tests.utils import (
    crear_votacion, cambiar_estado, crear_partido, crear_candidato, escenario_abierto,
)


def test_tarjeton_muestra_solo_votaciones_abiertas(client, anonimo):
    escenario_abierto(client, "Abierta", "Partido Verde")
    crear_votacion(client, "En borrador")

    r = anonimo.get("/tarjeton")
    assert r.status_code == 200
    assert [v["votacion"] for v in r.json()] == ["Abierta"]


def test_tarjeton_agrupa_partidos_y_candidatos(client, anonimo):
    votacion = crear_votacion(client)
    verde = crear_partido(client, "Partido Verde", votacion_id=votacion["id"])
    crear_partido(client, "Partido Azul", votacion_id=votacion["id"])  # sin candidatos
    candidato = crear_candidato(client, votacion["id"], verde["id"]).json()
    cambiar_estado(client, votacion["id"], "abierta")

    tarjeton = anonimo.get(f"/tarjeton?votacion_id={votacion['id']}").json()
    assert len(tarjeton) == 1
    partidos = {p["partido"]: p for p in tarjeton[0]["partidos"]}
    assert partidos["Partido Verde"]["candidatos"][0]["candidato_id"] == candidato["id"]
    # Un partido sin candidatos también aparece: se puede votar directo por él
    assert partidos["Partido Azul"]["candidatos"] == []


def test_tarjeton_no_expone_votos_ni_padron(client, anonimo):
    escenario_abierto(client)
    cuerpo = str(anonimo.get("/tarjeton").json()).lower()
    assert "cedula" not in cuerpo and "votos" not in cuerpo
