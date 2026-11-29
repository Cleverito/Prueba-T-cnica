"""
Service de Partido.

Orquesta las reglas de negocio sobre partidos, usando PartidoRepository
para el acceso a datos. Traduce situaciones del dominio a excepciones
de dominio (RecursoNoEncontrado, RecursoDuplicado, OperacionNoPermitida),
que luego exception_handlers.py traduce a HTTP. Cada cambio queda en la
bitácora, en la misma transacción.
"""

from app.models.partido import Partido
from app.repositories.partido_repository import PartidoRepository
from app.repositories.bitacora_repository import BitacoraRepository
from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    RecursoDuplicado,
    OperacionNoPermitida,
)


class PartidoService:
    def __init__(self, repository: PartidoRepository, bitacora: BitacoraRepository):
        self.repository = repository
        self.bitacora = bitacora
        self.db = repository.db

    def listar_todos(self) -> list[Partido]:
        return self.repository.listar_todos()

    def obtener_por_id(self, partido_id: int) -> Partido:
        partido = self.repository.obtener_por_id(partido_id)
        if partido is None:
            raise RecursoNoEncontrado("Partido", partido_id)
        return partido

    def crear(self, nombre: str, usuario_id: int) -> Partido:
        if self.repository.obtener_por_nombre(nombre) is not None:
            raise RecursoDuplicado("Partido", "nombre", nombre)
        partido = self.repository.crear(nombre=nombre)
        self.bitacora.registrar(usuario_id, "crear", "partido", None, f"Partido '{nombre}' creado")
        self.db.commit()
        return partido

    def actualizar(self, partido_id: int, nombre: str, usuario_id: int) -> Partido:
        partido = self.obtener_por_id(partido_id)  # lanza RecursoNoEncontrado si no existe

        existente = self.repository.obtener_por_nombre(nombre)
        if existente is not None and existente.id != partido_id:
            raise RecursoDuplicado("Partido", "nombre", nombre)

        anterior = partido.nombre
        self.repository.actualizar(partido, nombre=nombre)
        self.bitacora.registrar(usuario_id, "modificar", "partido", None,
                                f"Partido '{anterior}' renombrado a '{nombre}'")
        self.db.commit()
        return partido

    def actualizar_logo(self, partido_id: int, logo_url: str, usuario_id: int) -> Partido:
        partido = self.obtener_por_id(partido_id)
        self.repository.actualizar_logo(partido, logo_url=logo_url)
        self.bitacora.registrar(usuario_id, "modificar", "partido", None,
                                f"Logo del partido '{partido.nombre}' actualizado")
        self.db.commit()
        return partido

    def eliminar(self, partido_id: int, usuario_id: int) -> None:
        partido = self.obtener_por_id(partido_id)

        # Un partido con candidatos siempre está inscrito, así que esta
        # comprobación también cubre la regla anterior (RN-16).
        if self.repository.esta_inscrito(partido_id):
            raise OperacionNoPermitida(
                mensaje=(
                    f"No se puede eliminar el partido '{partido.nombre}' "
                    "porque está inscrito en al menos una votación"
                ),
                detalles={"partido_id": partido_id, "partido_nombre": partido.nombre},
            )

        nombre = partido.nombre
        self.repository.eliminar(partido)
        self.bitacora.registrar(usuario_id, "eliminar", "partido", None, f"Partido '{nombre}' eliminado")
        self.db.commit()
