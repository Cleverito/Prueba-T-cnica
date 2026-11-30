"""
Tests de Votación: ciclo de estados (RN-03, RN-04), qué se puede cambiar en
cada estado, inscripción de partidos, padrón y participación.
"""

from tests.utils import (
    CEDULA_1,
    CEDULA_2,
    crear_votacion,
    cambiar_estado,
    crear_partido,
    crear_candidato,
    inscribir,
    habilitar,
    escenario_abierto,
    votar,
)


def test_crear_votacion_nace_en_borrador(client):
    r = client.post(
        "/votaciones",
        json={"nombre": "Consejo 2026", "fecha_inicio": "2026-12-01T08:00:00",
              "fecha_cierre": "2026-12-01T16:00:00"},
    )
    assert r.status_code == 201
    assert r.json()["estado"] == "borrador"


def test_crear_votacion_con_cierre_antes_del_inicio_falla(client):
    r = client.post(
        "/votaciones",
        json={"nombre": "Consejo 2026", "fecha_inicio": "2026-12-01T16:00:00",
              "fecha_cierre": "2026-12-01T08:00:00"},
    )
    assert r.status_code == 422


def test_nombre_de_votacion_duplicado_falla(client):
    crear_votacion(client, "Consejo 2026")
    r = client.post(
        "/votaciones",
        json={"nombre": "Consejo 2026", "fecha_inicio": "2026-12-01T08:00:00",
              "fecha_cierre": "2026-12-01T16:00:00"},
    )
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "RECURSO_DUPLICADO"


def test_transiciones_validas_borrador_abierta_cerrada(client):
    votacion = crear_votacion(client)
    assert cambiar_estado(client, votacion["id"], "abierta")["estado"] == "abierta"
    assert cambiar_estado(client, votacion["id"], "cerrada")["estado"] == "cerrada"


def test_no_se_salta_ni_se_retrocede_de_estado(client):
    """RN-04: borrador no pasa directo a cerrada y una votación cerrada no se reabre."""
    votacion = crear_votacion(client)
    r = client.patch(f"/votaciones/{votacion['id']}/estado", json={"estado": "cerrada"})
    assert r.status_code == 409

    cambiar_estado(client, votacion["id"], "abierta")
    cambiar_estado(client, votacion["id"], "cerrada")
    r = client.patch(f"/votaciones/{votacion['id']}/estado", json={"estado": "abierta"})
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "OPERACION_NO_PERMITIDA"


def test_votacion_abierta_no_se_modifica_ni_se_elimina(client):
    votacion = crear_votacion(client, estado="abierta")

    r_put = client.put(
        f"/votaciones/{votacion['id']}",
        json={"nombre": "Otro nombre", "fecha_inicio": "2026-12-01T08:00:00",
              "fecha_cierre": "2026-12-01T16:00:00"},
    )
    r_del = client.delete(f"/votaciones/{votacion['id']}")
    assert r_put.status_code == 409
    assert r_del.status_code == 409


def test_eliminar_votacion_en_borrador_borra_en_cascada(client):
    """
    ON DELETE CASCADE: al borrar la votación salen sus inscripciones,
    candidatos y padrón; el partido sigue existiendo.
    """
    votacion = crear_votacion(client)
    partido = crear_partido(client, votacion_id=votacion["id"])
    crear_candidato(client, votacion["id"], partido["id"])
    habilitar(client, votacion["id"], CEDULA_1)

    r = client.delete(f"/votaciones/{votacion['id']}")
    assert r.status_code == 200
    assert client.get("/candidatos").json() == []
    assert client.get(f"/partidos/{partido['id']}").status_code == 200


def test_inscribir_partido_dos_veces_falla(client):
    votacion = crear_votacion(client)
    partido = crear_partido(client, votacion_id=votacion["id"])

    r = inscribir(client, votacion["id"], partido["id"])
    assert r.status_code == 409


def test_no_se_inscriben_partidos_con_la_votacion_abierta(client):
    votacion = crear_votacion(client, estado="abierta")
    partido = crear_partido(client)

    r = inscribir(client, votacion["id"], partido["id"])
    assert r.status_code == 409


def test_listar_partidos_inscritos(client):
    votacion = crear_votacion(client)
    crear_partido(client, "Partido Verde", votacion_id=votacion["id"])
    crear_partido(client, "Partido Azul")  # no inscrito

    r = client.get(f"/votaciones/{votacion['id']}/partidos")
    assert r.status_code == 200
    assert [i["partido"]["nombre"] for i in r.json()] == ["Partido Verde"]


def test_registrar_votantes_en_el_padron(client):
    """RF-08 / pk_votante: una cédula una vez por votación, pero en varias votaciones."""
    v1 = crear_votacion(client, "Votación 1")
    v2 = crear_votacion(client, "Votación 2")

    assert habilitar(client, v1["id"], CEDULA_1).status_code == 201
    assert habilitar(client, v1["id"], CEDULA_1).status_code == 409
    assert habilitar(client, v2["id"], CEDULA_1).status_code == 201


def test_cedula_con_formato_invalido_falla(client):
    """Misma regla que chk_votante_cedula: solo dígitos, de 6 a 10."""
    votacion = crear_votacion(client)
    assert habilitar(client, votacion["id"], "12AB").status_code == 422
    assert habilitar(client, votacion["id"], "123").status_code == 422


def test_participacion_solo_entrega_conteos(client):
    """RF-15: participación sin cédulas (vista vw_participacion)."""
    votacion, partido, _ = escenario_abierto(client, cedulas=(CEDULA_1, CEDULA_2))
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    r = client.get(f"/votaciones/{votacion['id']}/participacion")
    assert r.status_code == 200
    data = r.json()
    assert data["habilitados"] == 2
    assert data["votaron"] == 1
    assert data["votos_emitidos"] == 1
    assert data["porcentaje"] == 50.0
    assert CEDULA_1 not in str(data)


def test_padron_solo_lo_consulta_el_administrador():
    """
    Verificación estructural (decisión 26): las rutas GET del padrón exigen
    el rol de administrador; el testigo solo ve la participación en conteos.
    """
    from app.auth import requiere_admin
    from app.routers.votacion_router import router

    for route in router.routes:
        if "GET" in route.methods and "/votantes" in route.path:
            dependencias = {d.call for d in route.dependant.dependencies}
            assert requiere_admin in dependencias, route.path


def test_registrar_padron_en_lote(client):
    """
    Una sola transacción con INSERT ... ON CONFLICT DO NOTHING: registra las
    válidas, informa las que ya estaban y las de formato inválido.
    """
    votacion = crear_votacion(client)
    habilitar(client, votacion["id"], CEDULA_1)  # ya estaba en el padrón

    r = client.post(
        f"/votaciones/{votacion['id']}/votantes/lote",
        json={"cedulas": [CEDULA_1, CEDULA_2, "1000000003", "1000000003", "12AB", " "]},
    )
    assert r.status_code == 200
    assert r.json() == {"registradas": 2, "ya_registradas": [CEDULA_1], "invalidas": ["12AB"]}
    assert client.get(f"/votaciones/{votacion['id']}/participacion").json()["habilitados"] == 3


def test_padron_en_lote_deja_un_solo_registro_sin_cedulas(client):
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes/lote",
                json={"cedulas": [CEDULA_1, CEDULA_2, "1000000003"]})

    registros = client.get(f"/bitacora?votacion_id={votacion['id']}").json()
    padron = [r for r in registros if r["entidad"] == "votante"]
    assert len(padron) == 1
    assert "3 cédula(s)" in padron[0]["detalle"]
    assert CEDULA_1 not in str(registros)


def test_padron_en_lote_no_se_carga_en_votacion_cerrada(client):
    votacion = crear_votacion(client, estado="cerrada")
    r = client.post(f"/votaciones/{votacion['id']}/votantes/lote", json={"cedulas": [CEDULA_1]})
    assert r.status_code == 409


# ── CRUD del padrón (Votante): solo administrador ──
def test_listar_y_obtener_votantes_del_padron(client):
    votacion = crear_votacion(client)
    for cedula in ("1000000002", "1000000001"):
        client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": cedula})

    r = client.get(f"/votaciones/{votacion['id']}/votantes")
    assert r.status_code == 200
    assert [v["cedula"] for v in r.json()] == ["1000000001", "1000000002"]  # ordenado
    assert all(v["estado"] == "pendiente" for v in r.json())

    r = client.get(f"/votaciones/{votacion['id']}/votantes/1000000001")
    assert r.status_code == 200
    assert r.json() == {"votacion_id": votacion["id"], "cedula": "1000000001", "estado": "pendiente"}
    assert client.get(f"/votaciones/{votacion['id']}/votantes/1999999999").status_code == 404
    assert client.get("/votaciones/999/votantes").status_code == 404


def test_bloquear_y_desbloquear_votante(client):
    votacion, partido, _ = escenario_abierto(client, cedulas=(CEDULA_1,))
    url = f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}"

    r = client.put(url, json={"estado": "bloqueado"})
    assert r.status_code == 200 and r.json()["estado"] == "bloqueado"
    # Una cédula bloqueada no puede votar
    assert votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"]).status_code != 201

    assert client.put(url, json={"estado": "pendiente"}).json()["estado"] == "pendiente"
    assert votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"]).status_code == 201


def test_no_se_asigna_el_estado_voto_a_mano(client):
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": CEDULA_1})
    r = client.put(f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}", json={"estado": "voto"})
    assert r.status_code == 422


def test_cedula_que_ya_voto_no_se_modifica_ni_se_retira(client):
    votacion, partido, _ = escenario_abierto(client, cedulas=(CEDULA_1,))
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])
    url = f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}"

    assert client.put(url, json={"estado": "bloqueado"}).status_code == 409
    assert client.delete(url).status_code == 409
    assert client.get(url).json()["estado"] == "voto"


def test_retirar_votante_del_padron(client):
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": CEDULA_1})
    url = f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}"

    r = client.delete(url)
    assert r.status_code == 200
    assert r.json()["mensaje"] == "Cédula retirada del padrón"
    assert client.get(url).status_code == 404
    assert client.delete(url).status_code == 404


def test_padron_no_cambia_con_la_votacion_cerrada(client):
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": CEDULA_1})
    cambiar_estado(client, votacion["id"], "abierta")
    cambiar_estado(client, votacion["id"], "cerrada")
    url = f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}"
    assert client.put(url, json={"estado": "bloqueado"}).status_code == 409
    assert client.delete(url).status_code == 409


def test_cambios_del_padron_quedan_en_bitacora_sin_la_cedula(client):
    votacion = crear_votacion(client)
    client.post(f"/votaciones/{votacion['id']}/votantes", json={"cedula": CEDULA_1})
    url = f"/votaciones/{votacion['id']}/votantes/{CEDULA_1}"
    client.put(url, json={"estado": "bloqueado"})
    client.delete(url)

    registros = client.get(f"/bitacora?votacion_id={votacion['id']}").json()
    acciones = [(r["accion"], r["entidad"]) for r in registros]
    assert ("modificar", "votante") in acciones and ("eliminar", "votante") in acciones
    assert CEDULA_1 not in str(registros)
