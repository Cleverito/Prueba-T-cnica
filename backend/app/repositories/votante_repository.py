"""
Repository de Votante (padrón de cada votación).

IMPORTANTE: este repository nunca debe usarse para listar cédulas
(no existe un método listar intencionalmente). Cualquier consulta aquí
es puntual, por votación y cédula, nunca un volcado del padrón.
"""

from sqlalchemy.orm import Session

from app.models.votante import Votante, EstadoVotante


class VotanteRepository:
    def __init__(self, db: Session):
        self.db = db

    def obtener(self, votacion_id: int, cedula: str) -> Votante | None:
        return self.db.get(Votante, (votacion_id, cedula))

    def obtener_para_votar(self, votacion_id: int, cedula: str) -> Votante | None:
        """
        Igual que obtener(), pero bloquea la fila (SELECT ... FOR UPDATE)
        hasta que termine la transacción del voto. Si llegan dos solicitudes
        simultáneas con la misma cédula, la segunda espera; cuando la primera
        confirma, la segunda lee el estado 'voto' y es rechazada.
        """
        return (
            self.db.query(Votante)
            .filter(Votante.votacion_id == votacion_id, Votante.cedula == cedula)
            .with_for_update()
            .populate_existing()
            .first()
        )

    def crear(self, votacion_id: int, cedula: str) -> Votante:
        votante = Votante(votacion_id=votacion_id, cedula=cedula, estado=EstadoVotante.PENDIENTE)
        self.db.add(votante)
        self.db.commit()
        self.db.refresh(votante)
        return votante

    def marcar_como_voto(self, votante: Votante) -> Votante:
        """
        Marca el votante como que ya emitió su voto. Quien llama
        (VotoService) es responsable de ejecutar esto en la MISMA
        transacción que la creación del Voto correspondiente,
        haciendo commit() una sola vez al final de ambas operaciones.
        """
        votante.estado = EstadoVotante.VOTO
        self.db.flush()  # No cierra la transacción: ver VotoService
        return votante
