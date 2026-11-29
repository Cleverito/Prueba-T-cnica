from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.auth import requiere_usuario
from app.models.usuario import Usuario
from app.services.usuario_service import UsuarioService
from app.dependencies import get_usuario_service
from app.schemas.usuario_schema import TokenResponse, UsuarioResponse

router = APIRouter()


@router.post("/token", response_model=TokenResponse)
def iniciar_sesion(
    formulario: OAuth2PasswordRequestForm = Depends(),
    service: UsuarioService = Depends(get_usuario_service),
):
    """
    Inicio de sesión (RF-01). Recibe username y password como formulario,
    el formato estándar de OAuth2: así funciona también el botón "Authorize"
    de Swagger (/docs). Devuelve un JWT que se envía después en el encabezado
    Authorization: Bearer <token>.
    """
    return service.iniciar_sesion(formulario.username, formulario.password)


@router.get("/yo", response_model=UsuarioResponse)
def usuario_actual(usuario: Usuario = Depends(requiere_usuario)):
    """Datos de la cuenta que inició sesión (sin el hash de la contraseña)."""
    return usuario
