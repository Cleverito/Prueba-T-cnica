"""
Funciones de apoyo para armar escenarios en los tests.

Una votación pasa por borrador -> abierta -> cerrada. Los partidos y
candidatos se configuran en borrador; los votos solo entran con la
votación abierta. Estas funciones encapsulan ese recorrido.
"""

CEDULA_1 = "1000000001"
CEDULA_2 = "1000000002"


def crear_votacion(client, nombre="Votación de prueba", estado="borrador"):
    votacion = client.post(
        "/votaciones",
        json={
            "nombre": nombre,
            "fecha_inicio": "2026-12-01T08:00:00",
            "fecha_cierre": "2026-12-01T16:00:00",
        },
    ).json()
    if estado in ("abierta", "cerrada"):
        votacion = cambiar_estado(client, votacion["id"], "abierta")
    if estado == "cerrada":
        votacion = cambiar_estado(client, votacion["id"], "cerrada")
    return votacion


def cambiar_estado(client, votacion_id, estado):
    return client.patch(f"/votaciones/{votacion_id}/estado", json={"estado": estado}).json()


def crear_partido(client, nombre="Partido Verde", votacion_id=None):
    """Crea el partido y, si se indica, lo inscribe en la votación."""
    partido = client.post("/partidos", json={"nombre": nombre}).json()
    if votacion_id is not None:
        inscribir(client, votacion_id, partido["id"])
    return partido


def inscribir(client, votacion_id, partido_id):
    return client.post(f"/votaciones/{votacion_id}/partidos", json={"partido_id": partido_id})


def crear_candidato(client, votacion_id, partido_id, numero=1, nombre="Ana Pérez"):
    return client.post(
        "/candidatos",
        json={"votacion_id": votacion_id, "partido_id": partido_id, "numero": numero, "nombre": nombre},
    )


def habilitar(client, votacion_id, cedula):
    return client.post(f"/votaciones/{votacion_id}/votantes", json={"cedula": cedula})


def votar(client, votacion_id, cedula, candidato_id=None, partido_id=None):
    cuerpo = {"votacion_id": votacion_id}
    if candidato_id is not None:
        cuerpo["candidato_id"] = candidato_id
    if partido_id is not None:
        cuerpo["partido_id"] = partido_id
    return client.post(f"/votos?cedula={cedula}", json=cuerpo)


def escenario_abierto(client, nombre="Votación de prueba", nombre_partido="Partido Verde",
                      cedulas=(CEDULA_1, CEDULA_2)):
    """
    Votación abierta con un partido inscrito, un candidato (número 1) y
    las cédulas indicadas en el padrón. Devuelve (votacion, partido, candidato).
    """
    votacion = crear_votacion(client, nombre)
    partido = crear_partido(client, nombre_partido, votacion_id=votacion["id"])
    candidato = crear_candidato(client, votacion["id"], partido["id"]).json()
    for cedula in cedulas:
        habilitar(client, votacion["id"], cedula)
    votacion = cambiar_estado(client, votacion["id"], "abierta")
    return votacion, partido, candidato
