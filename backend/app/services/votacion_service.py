"""
Service de Votación.

Reglas de negocio que viven aquí (documento del proyecto, Tabla 6):
- RN-03: toda votación nace en borrador.
- RN-04: el estado solo avanza borrador -> abierta -> cerrada.
- RF-04: una votación solo se modifica o elimina mientras está en borrador.
- Los partidos solo se inscriben o retiran mientras la votación está en
  borrador (la oferta electoral no cambia una vez abierta).
- RF-08: el padrón se registra antes del cierre; una cédula solo una vez
  por votación (pk_votante). Una cédula que ya votó no se modifica ni se
  retira del padrón; las demás pueden bloquearse, desbloquearse o retirarse
  mientras la votación no esté cerrada.
- RF-16: cada acción queda en la bitácora, en la misma transacción.
"""

from app.models.votacion import Votacion, EstadoVotacion
from app.models.inscripcion import Inscripcion
from app.models.votante import Votante, EstadoVotante
from app.repositories.votacion_repository import VotacionRepository
from app.repositories.partido_repository import PartidoRepository
from app.repositories.votante_repository import VotanteRepository
from app.repositories.bitacora_repository import BitacoraRepository
import re

from app.exceptions.dominio_exceptions import (
    RecursoNoEncontrado,
    RecursoDuplicado,
    OperacionNoPermitida,
)


# Misma regla que chk_votante_cedula: solo dígitos, de 6 a 10.
_PATRON_CEDULA = re.compile(r"^[0-9]{6,10}$")


class VotacionService:
    def __init__(
        self,
        repository: VotacionRepository,
        partido_repository: PartidoRepository,
        votante_repository: VotanteRepository,
        bitacora: BitacoraRepository,
    ):
        self.repository = repository
        self.partido_repository = partido_repository
        self.votante_repository = votante_repository
        self.bitacora = bitacora
        self.db = repository.db

    # ── Consulta ──
    def listar_todas(self) -> list[Votacion]:
        return self.repository.listar_todas()

    def obtener_por_id(self, votacion_id: int) -> Votacion:
        votacion = self.repository.obtener_por_id(votacion_id)
        if votacion is None:
            raise RecursoNoEncontrado("Votación", votacion_id)
        return votacion

    def _exigir_borrador(self, votacion: Votacion, accion: str) -> None:
        if votacion.estado != EstadoVotacion.BORRADOR:
            raise OperacionNoPermitida(
                mensaje=f"No se puede {accion}: la votación '{votacion.nombre}' está {votacion.estado}",
                detalles={"votacion_id": votacion.id, "estado": votacion.estado},
            )

    def _validar_nombre_disponible(self, nombre: str, votacion_id_actual: int | None = None) -> None:
        existente = self.repository.obtener_por_nombre(nombre)
        if existente is not None and existente.id != votacion_id_actual:
            raise RecursoDuplicado("Votación", "nombre", nombre)

    # ── CRUD ──
    def crear(self, nombre: str, fecha_inicio, fecha_cierre, usuario_id: int) -> Votacion:
        self._validar_nombre_disponible(nombre)
        votacion = self.repository.crear(nombre, fecha_inicio, fecha_cierre)
        self.bitacora.registrar(usuario_id, "crear", "votacion", votacion.id,
                                f"Votación '{nombre}' creada")
        self.db.commit()
        return votacion

    def actualizar(self, votacion_id: int, nombre: str, fecha_inicio, fecha_cierre,
                   usuario_id: int) -> Votacion:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "modificar la votación")
        self._validar_nombre_disponible(nombre, votacion_id_actual=votacion_id)
        self.repository.actualizar(votacion, nombre, fecha_inicio, fecha_cierre)
        self.bitacora.registrar(usuario_id, "modificar", "votacion", votacion_id,
                                f"Votación '{nombre}' modificada")
        self.db.commit()
        return votacion

    def eliminar(self, votacion_id: int, usuario_id: int) -> None:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "eliminar la votación")
        nombre = votacion.nombre
        # votacion_id queda en NULL: la votación deja de existir, el nombre va en el detalle.
        self.bitacora.registrar(usuario_id, "eliminar", "votacion", None,
                                f"Votación '{nombre}' (id {votacion_id}) eliminada")
        self.repository.eliminar(votacion)
        self.db.commit()

    def cambiar_estado(self, votacion_id: int, nuevo_estado: str, usuario_id: int) -> Votacion:
        votacion = self.obtener_por_id(votacion_id)
        anterior = votacion.estado
        siguiente = EstadoVotacion.TRANSICIONES.get(anterior)
        if nuevo_estado != siguiente:
            raise OperacionNoPermitida(
                mensaje=(
                    f"Transición no permitida: {anterior} -> {nuevo_estado}. "
                    "El estado solo avanza borrador -> abierta -> cerrada."
                ),
                detalles={"estado_actual": anterior, "estado_solicitado": nuevo_estado},
            )
        self.repository.cambiar_estado(votacion, nuevo_estado)
        self.bitacora.registrar(usuario_id, "cambiar_estado", "votacion", votacion_id,
                                f"Votación '{votacion.nombre}': {anterior} -> {nuevo_estado}")
        self.db.commit()
        return votacion

    # ── Partidos inscritos ──
    def listar_partidos(self, votacion_id: int) -> list[Inscripcion]:
        self.obtener_por_id(votacion_id)
        return self.repository.listar_inscripciones(votacion_id)

    def inscribir_partido(self, votacion_id: int, partido_id: int, usuario_id: int) -> Inscripcion:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "inscribir partidos")
        partido = self.partido_repository.obtener_por_id(partido_id)
        if partido is None:
            raise RecursoNoEncontrado("Partido", partido_id)
        if self.repository.obtener_inscripcion(votacion_id, partido_id) is not None:
            raise RecursoDuplicado("Inscripción", "partido_id", partido_id,
                                   mensaje=f"El partido '{partido.nombre}' ya está inscrito en esta votación")
        inscripcion = self.repository.inscribir(votacion_id, partido_id)
        self.bitacora.registrar(usuario_id, "inscribir", "inscripcion", votacion_id,
                                f"Partido '{partido.nombre}' inscrito en '{votacion.nombre}'")
        self.db.commit()
        return inscripcion

    def retirar_partido(self, votacion_id: int, partido_id: int, usuario_id: int) -> None:
        votacion = self.obtener_por_id(votacion_id)
        self._exigir_borrador(votacion, "retirar partidos")
        inscripcion = self.repository.obtener_inscripcion(votacion_id, partido_id)
        if inscripcion is None:
            raise RecursoNoEncontrado("Inscripción del partido", partido_id)
        nombre_partido = inscripcion.partido.nombre
        self.repository.retirar_inscripcion(inscripcion)
        self.bitacora.registrar(usuario_id, "eliminar", "inscripcion", votacion_id,
                                f"Partido '{nombre_partido}' retirado de '{votacion.nombre}'")
        self.db.commit()

    # ── Padrón ──
    def registrar_votante(self, votacion_id: int, cedula: str, usuario_id: int) -> Votante:
        votacion = self.obtener_por_id(votacion_id)
        if votacion.estado == EstadoVotacion.CERRADA:
            raise OperacionNoPermitida(
                mensaje=f"No se pueden registrar votantes: la votación '{votacion.nombre}' está cerrada",
                detalles={"votacion_id": votacion_id},
            )
        if self.votante_repository.obtener(votacion_id, cedula) is not None:
            raise RecursoDuplicado("Votante", "cedula", cedula,
                                   mensaje="La cédula ya está en el padrón de esta votación")
        votante = self.votante_repository.crear(votacion_id, cedula)
        # La cédula NO se escribe en la bitácora: el testigo puede leerla y
        # así podría reconstruir el padrón, que nunca se expone.
        self.bitacora.registrar(usuario_id, "crear", "votante", votacion_id,
                                f"Cédula agregada al padrón de '{votacion.nombre}'")
        self.db.commit()
        return votante

    def registrar_votantes_lote(self, votacion_id: int, cedulas: list[str], usuario_id: int) -> dict:
        """
        Registro del padrón en lote: una sola transacción y un solo registro
        en la bitácora. Las cédulas con formato inválido se informan y no se
        envían a la base; las repetidas dentro de la lista se cuentan una vez;
        las que ya estaban en el padrón se informan como ya registradas.
        """
        votacion = self.obtener_por_id(votacion_id)
        if votacion.estado == EstadoVotacion.CERRADA:
            raise OperacionNoPermitida(
                mensaje=f"No se pueden registrar votantes: la votación '{votacion.nombre}' está cerrada",
                detalles={"votacion_id": votacion_id},
            )

        unicas = list(dict.fromkeys(c.strip() for c in cedulas if c.strip()))
        validas = [c for c in unicas if _PATRON_CEDULA.match(c)]
        invalidas = [c for c in unicas if not _PATRON_CEDULA.match(c)]

        insertadas = self.votante_repository.crear_lote(votacion_id, validas)
        ya_registradas = [c for c in validas if c not in insertadas]

        if insertadas:
            self.bitacora.registrar(
                usuario_id, "crear", "votante", votacion_id,
                f"{len(insertadas)} cédula(s) agregada(s) al padrón de '{votacion.nombre}'",
            )
        self.db.commit()
        return {
            "registradas": len(insertadas),
            "ya_registradas": ya_registradas,
            "invalidas": invalidas,
        }

    # ── Padrón: consulta, cambio de estado y retiro ──
    def listar_votantes(self, votacion_id: int) -> list[Votante]:
        self.obtener_por_id(votacion_id)
        return self.votante_repository.listar(votacion_id)

    def obtener_votante(self, votacion_id: int, cedula: str) -> Votante:
        self.obtener_por_id(votacion_id)
        votante = self.votante_repository.obtener(votacion_id, cedula)
        if votante is None:
            raise RecursoNoEncontrado("Votante", cedula)
        return votante

    def _votante_modificable(self, votacion_id: int, cedula: str, accion: str):
        """Reglas comunes de PUT y DELETE: votación no cerrada y cédula que no ha votado."""
        votacion = self.obtener_por_id(votacion_id)
        if votacion.estado == EstadoVotacion.CERRADA:
            raise OperacionNoPermitida(
                mensaje=f"No se puede {accion} una cédula: la votación '{votacion.nombre}' está cerrada",
                detalles={"votacion_id": votacion_id},
            )
        votante = self.votante_repository.obtener(votacion_id, cedula)
        if votante is None:
            raise RecursoNoEncontrado("Votante", cedula)
        if votante.estado == EstadoVotante.VOTO:
            raise OperacionNoPermitida(
                mensaje=f"No se puede {accion} una cédula que ya votó",
                detalles={"votacion_id": votacion_id},
            )
        return votacion, votante

    def cambiar_estado_votante(self, votacion_id: int, cedula: str, estado: str,
                               usuario_id: int) -> Votante:
        votacion, votante = self._votante_modificable(votacion_id, cedula, "modificar")
        anterior = votante.estado
        if anterior != estado:
            self.votante_repository.cambiar_estado(votante, estado)
            # Sin la cédula: el testigo lee la bitácora (ver registrar_votante).
            self.bitacora.registrar(usuario_id, "modificar", "votante", votacion_id,
                                    f"Una cédula del padrón de '{votacion.nombre}' pasó de {anterior} a {estado}")
        self.db.commit()
        return votante

    def eliminar_votante(self, votacion_id: int, cedula: str, usuario_id: int) -> None:
        votacion, votante = self._votante_modificable(votacion_id, cedula, "retirar")
        self.votante_repository.eliminar(votante)
        self.bitacora.registrar(usuario_id, "eliminar", "votante", votacion_id,
                                f"Cédula retirada del padrón de '{votacion.nombre}'")
        self.db.commit()

    def participacion(self, votacion_id: int) -> dict:
        self.obtener_por_id(votacion_id)
        return self.repository.participacion(votacion_id)
