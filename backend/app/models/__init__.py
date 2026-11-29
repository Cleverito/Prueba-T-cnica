# Importar todos los modelos aquí registra las 8 tablas en Base.metadata
# y permite que las relaciones declaradas con texto ("Partido.id == ...")
# se resuelvan sin depender del orden de importación.
from app.models.votacion import Votacion, EstadoVotacion
from app.models.partido import Partido
from app.models.inscripcion import Inscripcion
from app.models.candidato import Candidato
from app.models.votante import Votante, EstadoVotante
from app.models.voto import Voto
from app.models.usuario import Usuario, RolUsuario
from app.models.bitacora import Bitacora

__all__ = [
    "Votacion", "EstadoVotacion",
    "Partido",
    "Inscripcion",
    "Candidato",
    "Votante", "EstadoVotante",
    "Voto",
    "Usuario", "RolUsuario",
    "Bitacora",
]
