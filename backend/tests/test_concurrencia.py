"""
Prueba de concurrencia (objetivo específico 3 del proyecto).

50 solicitudes simultáneas con la misma cédula en la misma votación deben
registrar exactamente un voto. Lo garantiza el bloqueo de fila
SELECT ... FOR UPDATE sobre el votante (VotanteRepository.obtener_para_votar):
la primera transacción bloquea la fila, las demás esperan y, al continuar,
leen el estado 'voto' y son rechazadas.

Cada hilo usa su propia sesión (su propia conexión y transacción), igual
que lo harían 50 peticiones HTTP atendidas en paralelo.
"""

import threading

from sqlalchemy import text

from app.database import SessionLocal, engine
from app.repositories import (
    VotoRepository, CandidatoRepository, PartidoRepository,
    VotacionRepository, VotanteRepository,
)
from app.services import VotoService, VotanteService
from app.exceptions.dominio_exceptions import VotanteNoHabilitado
from tests.utils import CEDULA_1, escenario_abierto

SOLICITUDES = 50


def _servicio(db):
    return VotoService(
        db=db,
        repository=VotoRepository(db),
        candidato_repository=CandidatoRepository(db),
        partido_repository=PartidoRepository(db),
        votacion_repository=VotacionRepository(db),
        votante_service=VotanteService(VotanteRepository(db), VotacionRepository(db)),
    )


def test_50_solicitudes_simultaneas_registran_un_solo_voto(client):
    votacion, partido, _ = escenario_abierto(client, cedulas=(CEDULA_1,))

    barrera = threading.Barrier(SOLICITUDES)
    aceptados, rechazados, otros = [], [], []

    def votar():
        db = SessionLocal()
        try:
            barrera.wait()  # todas arrancan a la vez
            _servicio(db).registrar_voto(CEDULA_1, votacion["id"], None, partido["id"])
            aceptados.append(1)
        except VotanteNoHabilitado:
            rechazados.append(1)
        except Exception as exc:  # cualquier otro error es un fallo de la prueba
            otros.append(exc)
        finally:
            db.close()

    hilos = [threading.Thread(target=votar) for _ in range(SOLICITUDES)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join(timeout=60)

    assert otros == []
    assert len(aceptados) == 1
    assert len(rechazados) == SOLICITUDES - 1
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM voto")).scalar() == 1
