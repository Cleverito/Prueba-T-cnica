"""
Tests de Voto.

Cubren las reglas de negocio más sensibles del sistema:
- Derivación automática del partido a partir del candidato.
- Voto directo a partido (sin candidato), solo si está inscrito.
- Votos solo con la votación abierta y la cédula en su padrón (RN-13).
- Exclusividad: no se permite enviar candidato_id y partido_id juntos,
  ni ninguno de los dos.
- Inmutabilidad: no existen endpoints PUT/DELETE para votos.
"""

from tests.utils import (
    CEDULA_1,
    CEDULA_2,
    crear_votacion,
    cambiar_estado,
    crear_partido,
    escenario_abierto,
    votar,
)


def test_votar_por_candidato_deriva_partido_automaticamente(client):
    votacion, partido, candidato = escenario_abierto(client)

    r = votar(client, votacion["id"], CEDULA_1, candidato_id=candidato["id"])

    assert r.status_code == 201
    voto = r.json()
    assert voto["votacion_id"] == votacion["id"]
    assert voto["candidato"]["id"] == candidato["id"]
    # Regla central: el partido se derivó del candidato, sin que el
    # cliente lo haya enviado explícitamente.
    assert voto["partido"]["id"] == partido["id"]


def test_votar_directo_a_partido_sin_candidato(client):
    votacion, partido, _ = escenario_abierto(client)

    r = votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    assert r.status_code == 201
    voto = r.json()
    assert voto["candidato"] is None
    assert voto["partido"]["id"] == partido["id"]


def test_enviar_candidato_y_partido_juntos_falla(client):
    """Validación de Pydantic (VotoCreate.validar_exclusividad)."""
    votacion, partido, candidato = escenario_abierto(client)

    r = votar(client, votacion["id"], CEDULA_1, candidato_id=candidato["id"], partido_id=partido["id"])
    assert r.status_code == 422  # Error de validación de Pydantic


def test_no_enviar_ni_candidato_ni_partido_falla(client):
    votacion, _, _ = escenario_abierto(client)

    r = votar(client, votacion["id"], CEDULA_1)
    assert r.status_code == 422


def test_votar_con_cedula_fuera_del_padron_falla(client):
    votacion, partido, _ = escenario_abierto(client)

    r = votar(client, votacion["id"], "9999999999", partido_id=partido["id"])
    assert r.status_code == 403
    assert r.json()["error"]["codigo"] == "VOTANTE_NO_HABILITADO"


def test_votar_dos_veces_con_misma_cedula_falla(client):
    votacion, partido, _ = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    r = votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])
    assert r.status_code == 403
    assert r.json()["error"]["codigo"] == "VOTANTE_NO_HABILITADO"


def test_misma_cedula_vota_en_votaciones_distintas(client):
    """Multivotación: la unicidad del voto es por votación, no global."""
    v1, p1, _ = escenario_abierto(client, "Votación 1", "Partido Verde", cedulas=(CEDULA_1,))
    v2, p2, _ = escenario_abierto(client, "Votación 2", "Partido Azul", cedulas=(CEDULA_1,))

    assert votar(client, v1["id"], CEDULA_1, partido_id=p1["id"]).status_code == 201
    assert votar(client, v2["id"], CEDULA_1, partido_id=p2["id"]).status_code == 201


def test_no_se_vota_en_votacion_en_borrador_ni_cerrada(client):
    """RN-13: los votos solo se aceptan con la votación abierta."""
    borrador = crear_votacion(client, "En borrador")
    p = crear_partido(client, votacion_id=borrador["id"])
    r = votar(client, borrador["id"], CEDULA_1, partido_id=p["id"])
    assert r.status_code == 409

    votacion, partido, _ = escenario_abierto(client, "Cerrada", "Partido Azul")
    cambiar_estado(client, votacion["id"], "cerrada")
    r = votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "OPERACION_NO_PERMITIDA"


def test_votar_por_candidato_de_otra_votacion_falla(client):
    v1, _, candidato_v1 = escenario_abierto(client, "Votación 1", "Partido Verde")
    v2, _, _ = escenario_abierto(client, "Votación 2", "Partido Azul")

    r = votar(client, v2["id"], CEDULA_1, candidato_id=candidato_v1["id"])
    assert r.status_code == 400
    assert r.json()["error"]["codigo"] == "VALIDACION_FALLIDA"


def test_votar_por_partido_no_inscrito_falla(client):
    votacion, _, _ = escenario_abierto(client)
    otro = crear_partido(client, "Partido no inscrito")

    r = votar(client, votacion["id"], CEDULA_1, partido_id=otro["id"])
    assert r.status_code == 400
    assert r.json()["error"]["codigo"] == "VALIDACION_FALLIDA"


def test_voto_fallido_no_marca_al_votante(client):
    """Atomicidad (RNF-02): si el voto se rechaza, la cédula sigue pendiente."""
    votacion, partido, _ = escenario_abierto(client)
    otro = crear_partido(client, "Partido no inscrito")
    votar(client, votacion["id"], CEDULA_1, partido_id=otro["id"])  # rechazado

    r = votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])
    assert r.status_code == 201


def test_listar_votos_no_expone_cedula(client):
    """
    Garantía de secreto del voto: la respuesta de /votos nunca debe
    contener ningún campo relacionado con la cédula del votante.
    """
    votacion, partido, _ = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_2, partido_id=partido["id"])

    r = client.get(f"/votos?votacion_id={votacion['id']}")
    assert r.status_code == 200
    assert len(r.json()) == 1

    cuerpo_completo = str(r.json())
    assert "cedula" not in cuerpo_completo.lower()
    assert CEDULA_2 not in cuerpo_completo


def test_voto_no_tiene_endpoint_put_ni_delete():
    """
    Verificación estructural: el router de Voto no debe registrar
    rutas PUT ni DELETE. Esto formaliza en código la decisión de diseño
    de que un voto es inmutable.
    """
    from app.routers.voto_router import router

    metodos_registrados = {
        metodo for route in router.routes for metodo in route.methods
    }
    assert "PUT" not in metodos_registrados
    assert "DELETE" not in metodos_registrados
