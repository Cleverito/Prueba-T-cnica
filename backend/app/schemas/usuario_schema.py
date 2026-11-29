from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TokenResponse(BaseModel):
    """Respuesta de POST /auth/token (formato OAuth2 + datos útiles para el frontend)."""
    access_token: str
    token_type: str = "bearer"
    rol: str
    expira_en_minutos: int


class UsuarioResponse(BaseModel):
    """Cuenta de usuario. Nunca incluye el hash de la contraseña."""
    id: int
    nombre_usuario: str
    rol: str
    fecha_creacion: datetime
    fecha_vencimiento: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class TestigoCreate(BaseModel):
    """Cuenta de testigo con credenciales temporales (RF-02)."""
    model_config = ConfigDict(str_strip_whitespace=True)

    # Misma regla que chk_usuario_nombre_usuario.
    nombre_usuario: str = Field(..., pattern=r"^[A-Za-z0-9._-]{4,50}$")
    contrasena: str = Field(..., min_length=8, max_length=128)
    fecha_vencimiento: datetime


class VencimientoUpdate(BaseModel):
    fecha_vencimiento: datetime
