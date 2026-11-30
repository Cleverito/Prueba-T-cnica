"""
Repository de Votante (padrón de cada votación).

El padrón solo lo consulta el administrador (los routers lo exigen). Listarlo
no compromete el secreto del voto porque nadie ve resultados mientras la
votación está abierta: no hay forma de cruzar "esta cédula pasó a votó" con
"este partido sumó un voto" (docs/decisiones_diseno.md, puntos 6 y 26).
"""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.votante import Votante, EstadoVotante


class VotanteRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self, votacion_id: int) -> list[Votante]:
        return (
            self.db.query(Votante)
            .filter(Votante.votacion_id == votacion_id)
            .order_by(Votante.cedula)
            .all()
        )

    def obtener(self, votacion_id: int, cedula: str) -> Votante | None:
        return self.db.get(Votante, (votacion_id, cedula))

    def cambiar_estado(self, votante: Votante, estado: str) -> Votante:
        votante.estado = estado
        self.db.flush()
        return votante

    def eliminar(self, votante: Votante) -> None:
        self.db.delete(votante)
        self.db.flush()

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
        self.db.flush()
        self.db.refresh(votante)
        return votante

    def crear_lote(self, votacion_id: int, cedulas: list[str]) -> set[str]:
        """
        Inserta varias cédulas en una sola sentencia:
            INSERT ... ON CONFLICT ON CONSTRAINT pk_votante DO NOTHING RETURNING cedula
        Las que ya estaban en el padrón se omiten sin error. Devuelve las
        cédulas que sí se insertaron.
        """
        if not cedulas:
            return set()
        sentencia = (
            insert(Votante)
            .values([{"votacion_id": votacion_id, "cedula": c} for c in cedulas])
            .on_conflict_do_nothing(constraint="pk_votante")
            .returning(Votante.cedula)
        )
        insertadas = {fila[0] for fila in self.db.execute(sentencia)}
        self.db.flush()
        return insertadas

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
