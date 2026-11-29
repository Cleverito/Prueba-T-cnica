# Especificación de la API

API REST construida con FastAPI. La documentación interactiva (Swagger UI) está siempre disponible en `/docs` mientras el servidor está corriendo, generada automáticamente a partir de los schemas Pydantic.

## Formato de respuesta de error

Toda respuesta de error de la API sigue el mismo formato, sin excepción:

```json
{
  "error": {
    "codigo": "RECURSO_NO_ENCONTRADO",
    "mensaje": "El partido con id 7 no existe",
    "detalles": {
      "recurso": "Partido",
      "id_solicitado": 7
    }
  }
}
```

| Campo | Propósito |
|---|---|
| `codigo` | Constante estable, pensada para uso programático en el frontend (no cambia entre redacciones) |
| `mensaje` | Texto legible para mostrar al usuario |
| `detalles` | Contexto adicional específico del caso (puede ser un objeto vacío) |

## Catálogo de códigos de error

| Código | Status HTTP | Cuándo ocurre |
|---|---|---|
| `RECURSO_NO_ENCONTRADO` | 404 | Se solicita un `id` que no existe |
| `RECURSO_DUPLICADO` | 409 | Se intenta crear algo que viola una restricción de unicidad |
| `VALIDACION_FALLIDA` | 400 | Los datos de entrada no cumplen una regla de negocio |
| `OPERACION_NO_PERMITIDA` | 409 | El estado actual de los datos no permite la operación (ej. borrar un partido inscrito, votar en una votación cerrada, cambiar candidatos fuera de borrador) |
| `VOTANTE_NO_HABILITADO` | 403 | La cédula no está en el padrón de la votación, ya votó o está bloqueada |
| `ERROR_INTERNO` | 500 | Cualquier fallo no anticipado; nunca expone detalles internos al cliente |

Si una escritura llega a violar una restricción de la base de datos (por ejemplo, dos solicitudes simultáneas), la API responde con el mismo formato e indica la restricción en `detalles.restriccion`: UNIQUE → 409 `RECURSO_DUPLICADO`, FK → 409 `OPERACION_NO_PERMITIDA`, CHECK o NOT NULL → 400 `VALIDACION_FALLIDA`.

Las validaciones de formato de Pydantic (ej. tipo de dato incorrecto, campo faltante) devuelven `422` con el formato propio de FastAPI, no el formato anterior — son errores de la capa de transporte, no del dominio.

## Votaciones

Una votación nace en `borrador`; su estado solo avanza `borrador → abierta → cerrada`. Mientras está en borrador se configuran sus partidos y candidatos; los votos solo se aceptan con la votación abierta.

| Método | Endpoint | Body | Status éxito | Errores posibles |
|---|---|---|---|---|
| GET | `/votaciones` | — | 200 | — |
| GET | `/votaciones/{id}` | — | 200 | 404 |
| POST | `/votaciones` | `{ "nombre": string, "fecha_inicio": datetime, "fecha_cierre": datetime }` | 201 | 409 (nombre duplicado), 422 (cierre no posterior al inicio) |
| PUT | `/votaciones/{id}` | igual que POST | 200 | 404, 409 (no está en borrador o nombre duplicado), 422 |
| DELETE | `/votaciones/{id}` | — | 200 | 404, 409 (no está en borrador) |
| PATCH | `/votaciones/{id}/estado` | `{ "estado": "abierta" \| "cerrada" }` | 200 | 404, 409 (transición no permitida), 422 |
| GET | `/votaciones/{id}/partidos` | — | 200 | 404 |
| POST | `/votaciones/{id}/partidos` | `{ "partido_id": int }` | 201 | 404, 409 (ya inscrito o votación fuera de borrador) |
| DELETE | `/votaciones/{id}/partidos/{partido_id}` | — | 200 | 404, 409 (votación fuera de borrador) |
| POST | `/votaciones/{id}/votantes` | `{ "cedula": string }` (6 a 10 dígitos) | 201 | 404, 409 (cédula ya registrada o votación cerrada), 422 (formato) |
| GET | `/votaciones/{id}/participacion` | — | 200 | 404 |

Al eliminar una votación en borrador se eliminan en cascada sus inscripciones, candidatos y padrón. No existe ningún endpoint que liste el padrón: `participacion` devuelve solo conteos.

```json
{ "votacion_id": 3, "votacion": "Elección gremial 2026", "estado": "abierta",
  "habilitados": 6, "votaron": 3, "votos_emitidos": 3, "porcentaje": 50.0 }
```

## Partidos

| Método | Endpoint | Body | Status éxito | Errores posibles |
|---|---|---|---|---|
| GET | `/partidos` | — | 200 | — |
| GET | `/partidos/{id}` | — | 200 | 404 |
| POST | `/partidos` | `{ "nombre": string }` | 201 | 409, 422 |
| PUT | `/partidos/{id}` | `{ "nombre": string }` | 200 | 404, 409, 422 |
| DELETE | `/partidos/{id}` | — | 200 | 404, 409 (si está inscrito en alguna votación) |
| PATCH | `/partidos/{id}/logo` | multipart/form-data (archivo) | 200 | 404, 400 (formato de archivo no soportado) |

## Candidatos

| Método | Endpoint | Body / Query | Status éxito | Errores posibles |
|---|---|---|---|---|
| GET | `/candidatos?votacion_id=` | `votacion_id` opcional | 200 | — |
| GET | `/candidatos/{id}` | — | 200 | 404 |
| POST | `/candidatos` | `{ "votacion_id": int, "partido_id": int, "numero": int, "nombre": string }` | 201 | 404 (votación inexistente), 400 (partido no inscrito), 409 (número duplicado o votación fuera de borrador), 422 (número ≤ 0) |
| PUT | `/candidatos/{id}` | `{ "partido_id": int, "numero": int, "nombre": string }` | 200 | 404, 400, 409, 422 |
| DELETE | `/candidatos/{id}` | — | 200 | 404, 409 (tiene votos o votación fuera de borrador) |

La respuesta de `Candidato` incluye el objeto `Partido` completo anidado (no solo su `id`), para que el frontend pueda mostrar nombre y logo sin una llamada adicional.

## Votos

**Intencionalmente sin PUT ni DELETE**: un voto, una vez registrado, es inmutable. Ver `decisiones_diseno.md`.

| Método | Endpoint | Body / Query | Status éxito | Errores posibles |
|---|---|---|---|---|
| GET | `/votos?votacion_id=` | `votacion_id` opcional | 200 | — |
| GET | `/votos/{id}` | — | 200 | 404 |
| POST | `/votos?cedula=...` | `{ "votacion_id": int, "candidato_id": int }` **o** `{ "votacion_id": int, "partido_id": int }` | 201 | 404 (votación, candidato o partido inexistente), 409 (votación no abierta), 403 (cédula no habilitada o ya votó), 400 (candidato de otra votación o partido no inscrito), 422 (ambos o ningún campo) |

La `cedula` se envía como query parameter, no en el body, porque no forma parte del registro persistido del voto: solo se usa para validar y actualizar el estado del votante en el padrón. Las respuestas de este endpoint nunca incluyen ningún dato relacionado con la cédula.

## Votantes

| Método | Endpoint | Body | Status éxito | Respuesta |
|---|---|---|---|---|
| POST | `/votantes/verificar` | `{ "votacion_id": int, "cedula": string }` | 200 | `{ "puede_votar": bool, "mensaje": string }` |

Solo consulta: no agrega la cédula al padrón (eso lo hace el administrador en `POST /votaciones/{id}/votantes`). Devuelve 404 si la votación no existe. No existe ningún endpoint que liste votantes.

## Resultados

| Método | Endpoint | Status éxito | Respuesta |
|---|---|---|---|
| GET | `/resultados?votacion_id=` | 200 (404 si la votación no existe) | Conteo agregado jerárquico de esa votación |

```json
{
  "votacion_id": 1,
  "votacion": "Consejo estudiantil 2026",
  "estado": "cerrada",
  "total_votos": 1500,
  "por_partido": [
    {
      "partido_id": 1,
      "partido_nombre": "Partido Verde",
      "votos_totales": 800,
      "votos_directos_partido": 50,
      "candidatos": [
        { "candidato_id": 3, "candidato_nombre": "Ana Pérez", "numero": 1, "votos": 500 },
        { "candidato_id": 4, "candidato_nombre": "Luis Gómez", "numero": 2, "votos": 250 }
      ]
    }
  ]
}
```

`votos_totales` por partido equivale a la suma de los votos de sus candidatos más `votos_directos_partido` (votos sin candidato específico). Los conteos salen de las vistas `vw_resultados_partido` y `vw_resultados_candidato`, que agregan con `GROUP BY`/`COUNT` dentro de PostgreSQL. Los partidos inscritos sin votos aparecen con 0.
