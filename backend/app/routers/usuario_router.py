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


@router.get("/{usuario_id}", response_model=UsuarioResponse)
def obtener_usuario(usuario_id: int, service: UsuarioService = Depends(get_usuario_service)):
    return service.obtener_por_id(usuario_id)


@router.put("/{usuario_id}", response_model=UsuarioResponse)
def cambiar_vencimiento(
    usuario_id: int,
    datos: VencimientoUpdate,
    admin: Usuario = Depends(requiere_admin),
    service: UsuarioService = Depends(get_usuario_service),
):
    """Cambia la fecha de vencimiento de una cuenta de testigo (lo único editable)."""
    return service.cambiar_vencimiento(usuario_id, datos.fecha_vencimiento, admin.id)


@router.delete("/{usuario_id}", status_code=200)
def revocar_testigo(
    usuario_id: int,
    admin: Usuario = Depends(requiere_admin),
    service: UsuarioService = Depends(get_usuario_service),
):
    """
    Eliminación lógica: la cuenta vence en este momento, no puede iniciar
    sesión y su token deja de servir. La fila se conserva para que la
    bitácora y la lista de cuentas muestren quién tuvo acceso y hasta cuándo.
    """
    service.revocar(usuario_id, admin.id)
    return {"mensaje": "Cuenta de testigo revocada"}
