from fastapi import APIRouter, Depends

from app.auth import requiere_admin
from app.models.usuario import Usuario
from app.services.usuario_service import UsuarioService
from app.dependencies import get_usuario_service
from app.schemas.usuario_schema import UsuarioResponse, TestigoCreate, VencimientoUpdate

# Toda la gestión de cuentas es exclusiva del administrador (RF-02).
router = APIRouter(dependencies=[Depends(requiere_admin)])


@router.get("", response_model=list[UsuarioResponse])
def listar_usuarios(service: UsuarioService = Depends(get_usuario_service)):
    return service.listar_todos()


@router.post("/testigos", response_model=UsuarioResponse, status_code=201)
def crear_testigo(
    datos: TestigoCreate,
    admin: Usuario = Depends(requiere_admin),
    service: UsuarioService = Depends(get_usuario_service),
):
    return service.crear_testigo(
        datos.nombre_usuario, datos.contrasena, datos.fecha_vencimiento, admin.id
    )


@router.patch("/{usuario_id}/vencimiento", response_model=UsuarioResponse)
def cambiar_vencimiento(
    usuario_id: int,
    datos: VencimientoUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: UsuarioService = Depends(get_usuario_service),
):
    return service.cambiar_vencimiento(usuario_id, datos.fecha_vencimiento, admin.id)


@router.post("/{usuario_id}/revocar", response_model=UsuarioResponse)
def revocar_testigo(
    usuario_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: UsuarioService = Depends(get_usuario_service),
):
    """La cuenta vence en este momento: no puede iniciar sesión y su token deja de servir."""
    return service.revocar(usuario_id, admin.id)
