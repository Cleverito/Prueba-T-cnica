"""
Traducción centralizada de excepciones de dominio a respuestas HTTP.

Este es el ÚNICO lugar del proyecto que sabe qué status code HTTP
corresponde a cada excepción de dominio. Si en el futuro se cambia
de FastAPI a otro framework, solo este archivo necesita reescribirse;
los Services y Repositories permanecen intactos.

Formato de respuesta de error (consistente en todo el sistema):
{
  "error": {
    "codigo": "RECURSO_NO_ENCONTRADO",
    "mensaje": "El partido con id 7 no existe",
    "detalles": { "recurso": "Partido", "id_solicitado": 7 }
  }
}
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.exceptions.dominio_exceptions import (
    ErrorDominio,
    RecursoNoEncontrado,
    RecursoDuplicado,
    ValidacionFallida,
    OperacionNoPermitida,
    VotanteNoHabilitado,
    NoAutenticado,
    AccesoDenegado,
)

logger = logging.getLogger("sistema_electoral")

# Mapeo explícito: tipo de excepción de dominio -> status code HTTP.
# Mantenerlo como diccionario (en vez de if/elif repetidos) hace trivial
# agregar una nueva excepción de dominio en el futuro: solo se añade
# una línea aquí, sin tocar el resto de la lógica del handler.
_MAPEO_STATUS_CODE = {
    RecursoNoEncontrado: 404,
    RecursoDuplicado: 409,
    ValidacionFallida: 400,
    OperacionNoPermitida: 409,
    VotanteNoHabilitado: 403,
    NoAutenticado: 401,
    AccesoDenegado: 403,
}


def _construir_respuesta_error(codigo: str, mensaje: str, detalles: dict) -> dict:
    return {
        "error": {
            "codigo": codigo,
            "mensaje": mensaje,
            "detalles": detalles,
        }
    }


# Errores de integridad que rechaza la propia base de datos (database/01_ddl.sql),
# identificados por su código SQLSTATE. Normalmente los Services los evitan
# antes de escribir; si alguno llega hasta PostgreSQL (por ejemplo, dos
# solicitudes simultáneas), se responde con un error claro en vez de un 500.
_MAPEO_INTEGRIDAD = {
    "23505": (409, "RECURSO_DUPLICADO", "El dato ya existe (restricción UNIQUE o PRIMARY KEY)"),
    "23503": (409, "OPERACION_NO_PERMITIDA", "La operación viola una clave foránea"),
    "23514": (400, "VALIDACION_FALLIDA", "El dato no cumple una restricción CHECK"),
    "23502": (400, "VALIDACION_FALLIDA", "Falta un dato obligatorio (NOT NULL)"),
}


# Mensaje legible para las restricciones que un usuario puede llegar a violar.
# La respuesta incluye siempre el nombre técnico en detalles.restriccion.
_MENSAJES_RESTRICCION = {
    "chk_usuario_vencimiento": "La fecha de vencimiento debe ser posterior al momento de crear la cuenta",
    "chk_votacion_fechas": "La fecha de cierre debe ser posterior a la fecha de inicio",
    "chk_votante_cedula": "La cédula debe tener solo dígitos, entre 6 y 10",
    "chk_candidato_numero": "El número del candidato debe ser mayor que cero",
    "chk_partido_logo_url": "El logo debe ser una URL http(s) o un archivo subido",
    "uq_votacion_nombre": "Ya existe una votación con ese nombre",
    "uq_partido_nombre": "Ya existe un partido con ese nombre",
    "uq_usuario_nombre_usuario": "Ya existe un usuario con ese nombre",
    "uq_candidato_numero": "Ese número ya lo tiene otro candidato del partido en esta votación",
    "pk_votante": "La cédula ya está en el padrón de esta votación",
    "trg_voto_inmutable": "Un voto no puede modificarse ni eliminarse",
    "trg_bitacora_inmutable": "La bitácora no puede modificarse ni eliminarse",
}


def registrar_handlers(app: FastAPI) -> None:
    """
    Registra en la aplicación FastAPI los manejadores de excepciones.
    Se llama una sola vez desde main.py al iniciar la aplicación.
    """

    @app.exception_handler(ErrorDominio)
    async def manejar_error_dominio(request: Request, exc: ErrorDominio):
        status_code = _MAPEO_STATUS_CODE.get(type(exc), 400)
        # El estándar de OAuth2 pide indicar el esquema de autenticación en los 401.
        headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
        return JSONResponse(
            status_code=status_code,
            content=_construir_respuesta_error(exc.codigo, exc.mensaje, exc.detalles),
            headers=headers,
        )

    @app.exception_handler(IntegrityError)
    async def manejar_error_integridad(request: Request, exc: IntegrityError):
        original = exc.orig
        sqlstate = getattr(original, "pgcode", None)
        status_code, codigo, mensaje = _MAPEO_INTEGRIDAD.get(
            sqlstate, (409, "OPERACION_NO_PERMITIDA", "La base de datos rechazó la operación")
        )
        diag = getattr(original, "diag", None)
        restriccion = getattr(diag, "constraint_name", None)
        mensaje = _MENSAJES_RESTRICCION.get(restriccion, mensaje)
        return JSONResponse(
            status_code=status_code,
            content=_construir_respuesta_error(
                codigo, mensaje, {"restriccion": restriccion} if restriccion else {}
            ),
        )

    @app.exception_handler(Exception)
    async def manejar_error_inesperado(request: Request, exc: Exception):
        # Cualquier excepción NO anticipada (fallo de red, BD caída, bug no
        # contemplado). Se registra el detalle real en logs del servidor,
        # pero NUNCA se expone ese detalle interno al cliente: filtrar
        # trazas de error al exterior es un riesgo de seguridad.
        logger.exception("Error interno no controlado")
        return JSONResponse(
            status_code=500,
            content=_construir_respuesta_error(
                codigo="ERROR_INTERNO",
                mensaje="Ocurrió un error interno. Intenta de nuevo más tarde.",
                detalles={},
            ),
        )
