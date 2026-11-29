from pydantic import BaseModel, ConfigDict, Field


class VotanteVerificarRequest(BaseModel):
    """Votación y cédula que el votante quiere verificar antes de votar."""
    model_config = ConfigDict(str_strip_whitespace=True)

    votacion_id: int
    cedula: str = Field(..., min_length=1, max_length=15)


class VotanteVerificarResponse(BaseModel):
    """
    Respuesta de la verificación de cédula.

    Importante (ver docs/decisiones_diseno.md): esta respuesta NUNCA
    expone el padrón ni permite recuperar el estado de una cédula ajena
    por fuera de este flujo puntual. Solo informa si la cédula que se
    acaba de consultar puede pasar a votar en esa votación.
    """
    puede_votar: bool
    mensaje: str
