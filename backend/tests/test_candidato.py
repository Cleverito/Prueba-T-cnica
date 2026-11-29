"""Tests del CRUD de Candidato: inscripción del partido, unicidad compuesta y RN-08."""

from tests.utils import (
    CEDULA_1,
    crear_votacion,
    crear_partido,
    crear_candidato,
    escenario_abierto,
    votar,
)


def test_crear_candidato(client):
    votacion = crear_votacion(client)
    partido = crear_partido(client, votacion_id=votacion["id"])

    r = crear_candidato(client, votacion["id"], partido["id"], numero=1)
    assert r.status_code == 201
    data = r.json()
    assert data["nombre"] == "Ana Pérez"
    assert data["numero"] == 1
    assert data["votacion_id"] == votacion["id"]
    # El partido viene anidado completo, no solo el id (decisión de diseño)
    assert data["partido"]["nombre"] == "Partido Verde"


def test_crear_candidato_con_votacion_inexistente_da_404(client):
    partido = crear_partido(client)
    r = crear_candidato(client, 999, partido["id"])
    assert r.status_code == 404
    assert r.json()["error"]["codigo"] == "RECURSO_NO_ENCONTRADO"


def test_crear_candidato_de_partido_no_inscrito_falla(client):
    """RN-06: el partido debe estar inscrito en la votación del candidato."""
    votacion = crear_votacion(client)
    partido = crear_partido(client)  # existe, pero no está inscrito

    r = crear_candidato(client, votacion["id"], partido["id"])
    assert r.status_code == 400
    assert r.json()["error"]["codigo"] == "VALIDACION_FALLIDA"


def test_numero_debe_ser_positivo(client):
    votacion = crear_votacion(client)
    partido = crear_partido(client, votacion_id=votacion["id"])

    r = crear_candidato(client, votacion["id"], partido["id"], numero=0)
    assert r.status_code == 422


def test_mismo_numero_en_mismo_partido_y_votacion_falla(client):
    """Unicidad compuesta (uq_candidato_numero): (votacion, partido, numero)."""
    votacion = crear_votacion(client)
    partido = crear_partido(client, votacion_id=votacion["id"])
    crear_candidato(client, votacion["id"], partido["id"], numero=1)

    r = crear_candidato(client, votacion["id"], partido["id"], numero=1, nombre="Otro Candidato")
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "RECURSO_DUPLICADO"


def test_mismo_numero_en_partidos_distintos_es_valido(client):
    votacion = crear_votacion(client)
    partido1 = crear_partido(client, "Partido Verde", votacion_id=votacion["id"])
    partido2 = crear_partido(client, "Partido Azul", votacion_id=votacion["id"])

    r1 = crear_candidato(client, votacion["id"], partido1["id"], numero=1)
    r2 = crear_candidato(client, votacion["id"], partido2["id"], numero=1, nombre="Luis Gómez")

    assert r1.status_code == 201
    assert r2.status_code == 201


def test_mismo_numero_en_otra_votacion_es_valido(client):
    """Multivotación: el mismo partido puede usar el número 1 en cada votación."""
    v1 = crear_votacion(client, "Votación 1")
    v2 = crear_votacion(client, "Votación 2")
    partido = crear_partido(client, votacion_id=v1["id"])
    client.post(f"/votaciones/{v2['id']}/partidos", json={"partido_id": partido["id"]})

    assert crear_candidato(client, v1["id"], partido["id"], numero=1).status_code == 201
    assert crear_candidato(client, v2["id"], partido["id"], numero=1).status_code == 201


def test_listar_candidatos_por_votacion(client):
    v1 = crear_votacion(client, "Votación 1")
    v2 = crear_votacion(client, "Votación 2")
    p1 = crear_partido(client, "Partido Verde", votacion_id=v1["id"])
    p2 = crear_partido(client, "Partido Azul", votacion_id=v2["id"])
    crear_candidato(client, v1["id"], p1["id"])
    crear_candidato(client, v2["id"], p2["id"], nombre="Luis Gómez")

    r = client.get(f"/candidatos?votacion_id={v1['id']}")
    assert r.status_code == 200
    assert [c["nombre"] for c in r.json()] == ["Ana Pérez"]


def test_no_se_inscriben_candidatos_con_la_votacion_abierta(client):
    """RN-08: los candidatos solo cambian mientras la votación está en borrador."""
    votacion, partido, _ = escenario_abierto(client)

    r = crear_candidato(client, votacion["id"], partido["id"], numero=2, nombre="Tardío")
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "OPERACION_NO_PERMITIDA"


def test_eliminar_candidato_con_votos_falla(client):
    votacion, _, candidato = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, candidato_id=candidato["id"])

    r = client.delete(f"/candidatos/{candidato['id']}")
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "OPERACION_NO_PERMITIDA"
