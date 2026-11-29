"""Service de consulta de la bitácora (RF-17). Solo lectura."""

from app.repositories.bitacora_repository import BitacoraRepository


class BitacoraService:
    def __init__(self, repository: BitacoraRepository):
        self.repository = repository

    def consultar(self, votacion_id: int | None = None, usuario: str | None = None) -> list[dict]:
        return self.repository.consultar(votacion_id=votacion_id, usuario=usuario)
