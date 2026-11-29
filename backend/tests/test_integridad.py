"""
Tests de integridad en la propia base de datos (RNF-01).

Escriben directamente con SQL, sin pasar por la API, para comprobar que
PostgreSQL rechaza por sí mismo los datos inconsistentes, aunque algún
cliente se salte el backend.
"""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import engine
from tests.utils import CEDULA_1, crear_votacion, crear_partido, crear_candidato, escenario_abierto, votar


def _ejecutar(sql, **params):
    with engine.begin() as conn:
        return conn.execute(text(sql), params)


def test_la_base_rechaza_voto_con_candidato_de_otro_partido(client):
    """fk_voto_candidato: el candidato votado debe ser del partido del voto."""
    votacion = crear_votacion(client)
    verde = crear_partido(client, "Partido Verde", votacion_id=votacion["id"])
    azul = crear_partido(client, "Partido Azul", votacion_id=votacion["id"])
    candidato = crear_candidato(client, votacion["id"], verde["id"]).json()

    with pytest.raises(IntegrityError) as error:
        _ejecutar(
            "INSERT INTO voto (votacion_id, partido_id, candidato_id) VALUES (:v, :p, :c)",
            v=votacion["id"], p=azul["id"], c=candidato["id"],
        )
    assert "fk_voto_candidato" in str(error.value)


def test_la_base_rechaza_estado_y_cedula_invalidos(client):
    """chk_votacion_estado y chk_votante_cedula, sin pasar por la API."""
    votacion = crear_votacion(client)

    with pytest.raises(IntegrityError) as error:
        _ejecutar("UPDATE votacion SET estado = 'anulada' WHERE id = :v", v=votacion["id"])
    assert "chk_votacion_estado" in str(error.value)

    with pytest.raises(IntegrityError) as error:
        _ejecutar("INSERT INTO votante (votacion_id, cedula) VALUES (:v, '12AB')", v=votacion["id"])
    assert "chk_votante_cedula" in str(error.value)


def test_no_se_borra_una_votacion_con_votos(client):
    """
    La cascada votacion -> inscripcion se detiene en voto (RESTRICT):
    se rechaza todo el DELETE y no se borra nada.
    """
    votacion, partido, _ = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    with pytest.raises(IntegrityError) as error:
        _ejecutar("DELETE FROM votacion WHERE id = :v", v=votacion["id"])
    assert "fk_voto_inscripcion" in str(error.value)

    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM voto")).scalar() == 1


def test_bitacora_sobrevive_al_borrar_la_votacion(client):
    """
    fk_bitacora_votacion: ON DELETE SET NULL conserva el registro de auditoría.
    trg_bitacora_inmutable permite justamente ese cambio y ningún otro.
    """
    votacion = crear_votacion(client)  # deja un registro 'crear' con votacion_id

    r = client.delete(f"/votaciones/{votacion['id']}")
    assert r.status_code == 200

    with engine.connect() as conn:
        fila = conn.execute(
            text("SELECT votacion_id, detalle FROM bitacora WHERE accion = 'crear' AND entidad = 'votacion'")
        ).one()
    assert fila.votacion_id is None
    assert "Votación de prueba" in fila.detalle


def test_la_base_impide_modificar_o_borrar_votos(client):
    """trg_voto_inmutable (RN-15), aunque se use SQL directo."""
    votacion, partido, _ = escenario_abierto(client)
    votar(client, votacion["id"], CEDULA_1, partido_id=partido["id"])

    for sql in ("UPDATE voto SET fecha_hora = NOW()", "DELETE FROM voto"):
        with pytest.raises(IntegrityError) as error:
            _ejecutar(sql)
        assert "no puede modificarse ni eliminarse" in str(error.value)


def test_la_base_impide_modificar_o_borrar_la_bitacora(client):
    """trg_bitacora_inmutable (RN-19), aunque se use SQL directo."""
    crear_votacion(client)

    for sql in ("UPDATE bitacora SET detalle = 'alterado'", "DELETE FROM bitacora"):
        with pytest.raises(IntegrityError) as error:
            _ejecutar(sql)
        assert "no puede modificarse ni eliminarse" in str(error.value)


def test_violacion_de_restriccion_en_la_base_se_traduce_a_error_claro(client, monkeypatch):
    """
    Si una escritura llega a PostgreSQL y viola una restricción (por ejemplo,
    dos solicitudes simultáneas que pasan la validación previa), la API
    responde 409 con el nombre de la restricción, no un 500.
    """
    from app.services.votacion_service import VotacionService

    crear_votacion(client, "Consejo 2026")
    # Se desactiva la validación del Service para que el duplicado llegue a la base.
    monkeypatch.setattr(VotacionService, "_validar_nombre_disponible", lambda *a, **k: None)

    r = client.post(
        "/votaciones",
        json={"nombre": "Consejo 2026", "fecha_inicio": "2026-12-01T08:00:00",
              "fecha_cierre": "2026-12-01T16:00:00"},
    )
    assert r.status_code == 409
    assert r.json()["error"]["codigo"] == "RECURSO_DUPLICADO"
    assert r.json()["error"]["detalles"]["restriccion"] == "uq_votacion_nombre"
