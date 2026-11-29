"""
Dependencias de FastAPI reutilizables en los routers.

Centraliza la construcción de la cadena Repository -> Service para
cada entidad. Cada función aquí es una "fábrica" que FastAPI invoca
automáticamente por cada request gracias a Depends(), inyectando
una sesión de base de datos fresca (ver get_db en database.py).

Esto evita repetir "db = Depends(get_db); repo = XRepository(db);
service = XService(repo)" en cada endpoint de cada router.
"""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories import (
    VotacionRepository,
    PartidoRepository,
    CandidatoRepository,
    VotoRepository,
    VotanteRepository,
    UsuarioRepository,
    BitacoraRepository,
)
from app.services import (
    VotacionService,
    PartidoService,
    CandidatoService,
    VotoService,
    VotanteService,
    ResultadosService,
    UsuarioService,
    BitacoraService,
    TarjetonService,
)


def get_votacion_service(db: Session = Depends(get_db)) -> VotacionService:
    return VotacionService(
        VotacionRepository(db), PartidoRepository(db), VotanteRepository(db), BitacoraRepository(db)
    )


def get_partido_service(db: Session = Depends(get_db)) -> PartidoService:
    return PartidoService(PartidoRepository(db), BitacoraRepository(db))


def get_candidato_service(db: Session = Depends(get_db)) -> CandidatoService:
    return CandidatoService(CandidatoRepository(db), VotacionRepository(db), BitacoraRepository(db))


def get_votante_service(db: Session = Depends(get_db)) -> VotanteService:
    return VotanteService(VotanteRepository(db), VotacionRepository(db))


def get_voto_service(db: Session = Depends(get_db)) -> VotoService:
    return VotoService(
        db=db,
        repository=VotoRepository(db),
        candidato_repository=CandidatoRepository(db),
        partido_repository=PartidoRepository(db),
        votacion_repository=VotacionRepository(db),
        votante_service=VotanteService(VotanteRepository(db), VotacionRepository(db)),
    )


def get_resultados_service(db: Session = Depends(get_db)) -> ResultadosService:
    return ResultadosService(db)


def get_usuario_service(db: Session = Depends(get_db)) -> UsuarioService:
    return UsuarioService(UsuarioRepository(db), BitacoraRepository(db))


def get_bitacora_service(db: Session = Depends(get_db)) -> BitacoraService:
    return BitacoraService(BitacoraRepository(db))


def get_tarjeton_service(db: Session = Depends(get_db)) -> TarjetonService:
    return TarjetonService(db)
