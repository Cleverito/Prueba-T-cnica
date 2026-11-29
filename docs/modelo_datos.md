# Modelo de datos

El sistema usa PostgreSQL (relacional) porque el dominio depende de relaciones con integridad referencial fuerte y de transacciones ACID: un voto no puede quedar registrado a medias ni duplicarse por una falla parcial.

La **fuente de verdad del esquema son los scripts de [`database/`](../database)**, no los modelos de SQLAlchemy:

| Archivo | Contenido |
|---|---|
| `01_ddl.sql` | Las 8 tablas, con todas sus restricciones nombradas (`pk_`, `uq_`, `chk_`, `fk_`), índices (`idx_`) y los triggers de inmutabilidad (`trg_`). Se puede ejecutar varias veces. |
| `02_vistas.sql` | Las 6 vistas de consulta (`vw_`). |
| `03_datos.sql` | Datos de prueba para desarrollo (al menos 5 filas por tabla). |
| `migraciones/desde_prueba_tecnica.sql` | Migra una base de la versión anterior (4 tablas) al esquema actual sin perder registros. |

## Diagrama entidad-relación (notación de Chen)

![Diagrama entidad-relación del sistema electoral en notación de Chen](imagenes/erd_chen.png)

**Nota importante**: no existe ninguna relación entre `Voto` y `Votante`. Esta ausencia es intencional: ver [`decisiones_diseno.md`](decisiones_diseno.md) sobre el secreto del voto.

## Resumen de tablas

| Tabla | Qué representa | Clave primaria |
|---|---|---|
| `votacion` | Proceso electoral independiente, con estado borrador, abierta o cerrada | `id` |
| `partido` | Partido político (existe una sola vez en el sistema) | `id` |
| `inscripcion` | Entidad asociativa: qué partidos participan en cada votación (N:M) | `(votacion_id, partido_id)` |
| `candidato` | Persona postulada por un partido inscrito en una votación | `id` |
| `votante` | Cédula del padrón de una votación (entidad débil de `votacion`) | `(votacion_id, cedula)` |
| `voto` | Voto emitido, sin ningún dato del votante | `id` |
| `usuario` | Cuenta de administrador o testigo | `id` |
| `bitacora` | Registro de auditoría de las acciones administrativas | `id` |

`usuario` guarda las cuentas de administrador y testigo (contraseñas con Argon2id); `bitacora` recibe un registro por cada acción administrativa, escrito por el backend en la misma transacción que la acción.

## Restricciones por tabla

| Tabla | Restricciones principales |
|---|---|
| `votacion` | `uq_votacion_nombre` · `chk_votacion_nombre` (no vacío) · `chk_votacion_fechas` (cierre > inicio) · `chk_votacion_estado` (borrador, abierta, cerrada; DEFAULT borrador) |
| `partido` | `uq_partido_nombre` · `chk_partido_nombre` · `chk_partido_logo_url` (URL `http(s)://` o ruta `/static/logos/`) |
| `inscripcion` | `fk_inscripcion_votacion` · `fk_inscripcion_partido` · `idx_inscripcion_partido` |
| `candidato` | `uq_candidato_numero` (votación, partido, número) · `uq_candidato_id_votacion_partido` · `chk_candidato_numero` (> 0) · `chk_candidato_nombre` · `fk_candidato_inscripcion` (FK compuesta) |
| `votante` | `chk_votante_cedula` (6 a 10 dígitos) · `chk_votante_estado` (pendiente, voto, bloqueado) · `fk_votante_votacion` |
| `voto` | `fk_voto_inscripcion` (FK compuesta) · `fk_voto_candidato` (FK compuesta, el candidato debe ser del partido y la votación del voto) · `idx_voto_inscripcion` · `idx_voto_candidato` |
| `usuario` | `uq_usuario_nombre_usuario` · `chk_usuario_nombre_usuario` · `chk_usuario_hash` · `chk_usuario_rol` · `chk_usuario_vencimiento` (el testigo vence, el administrador no) |
| `bitacora` | `chk_bitacora_accion` · `chk_bitacora_entidad` · `fk_bitacora_usuario` · `fk_bitacora_votacion` · `idx_bitacora_usuario` · `idx_bitacora_votacion` |

## Claves foráneas y su comportamiento

Todas tienen `ON UPDATE RESTRICT`: las claves no se modifican.

| Tabla | Columnas | Referencia | ON DELETE | Por qué |
|---|---|---|---|---|
| `inscripcion` | `votacion_id` | `votacion(id)` | CASCADE | Una inscripción no existe sin su votación |
| `inscripcion` | `partido_id` | `partido(id)` | RESTRICT | No se borra un partido inscrito |
| `candidato` | `votacion_id, partido_id` | `inscripcion` | CASCADE | Si se retira la inscripción, salen sus candidatos |
| `votante` | `votacion_id` | `votacion(id)` | CASCADE | El padrón pertenece a una sola votación |
| `voto` | `votacion_id, partido_id` | `inscripcion` | RESTRICT | Los votos son el resultado: nada de lo que dependen puede borrarse |
| `voto` | `candidato_id, votacion_id, partido_id` | `candidato` | RESTRICT | `SET NULL` convertiría un voto por candidato en voto por partido |
| `bitacora` | `usuario_id` | `usuario(id)` | RESTRICT | La auditoría debe saber quién actuó |
| `bitacora` | `votacion_id` | `votacion(id)` | SET NULL | El registro sobrevive a la votación |

**Cadena de protección**: borrar una votación borra en cascada sus inscripciones, candidatos y padrón; pero si tiene votos, `fk_voto_inscripcion` rechaza todo el borrado. Solo se pueden eliminar votaciones sin votos.

## Vistas

| Vista | Para qué |
|---|---|
| `vw_resultados_partido` | Votos por partido en cada votación (incluye partidos inscritos con 0 votos). La usa `GET /resultados`. |
| `vw_resultados_candidato` | Votos por candidato en cada votación. La usa `GET /resultados`. |
| `vw_participacion` | Habilitados, votaron, votos emitidos y porcentaje, sin cédulas. La usa `GET /votaciones/{id}/participacion`. |
| `vw_oferta_electoral` | Partidos y candidatos de las votaciones abiertas. La usa `GET /tarjeton` (público). |
| `vw_bitacora_detalle` | Bitácora con el nombre del usuario y de la votación. La usa `GET /bitacora`. |
| `vw_usuario_publico` | Usuarios sin el hash de la contraseña, con un campo `vigente`. |

## Triggers de inmutabilidad

| Trigger | Tabla | Qué impide |
|---|---|---|
| `trg_voto_inmutable` | `voto` | Cualquier `UPDATE` o `DELETE` (RN-15) |
| `trg_bitacora_inmutable` | `bitacora` | Cualquier `UPDATE` o `DELETE` (RN-19), salvo el `SET NULL` de `fk_bitacora_votacion` al eliminar una votación en borrador |

Rechazan el cambio con el SQLSTATE `23001` (*restrict_violation*), aunque se use SQL directo. No cubren `TRUNCATE`, que requiere ser dueño de la tabla (lo usan los tests para vaciar la base).

## Reglas que se aplican en el backend

Algunas reglas dependen del estado de otra fila o de una transición, y no se expresan con un `CHECK` ni una FK. Se aplican en la capa de Service:

| Regla | Dónde |
|---|---|
| El estado solo avanza borrador → abierta → cerrada | `VotacionService.cambiar_estado` |
| La votación, sus inscripciones y sus candidatos solo cambian en borrador | `VotacionService`, `CandidatoService` |
| Solo se vota con la votación abierta y la cédula pendiente en su padrón | `VotoService`, `VotanteService` |
| El voto y el cambio de estado del votante se confirman juntos | `VotoService.registrar_voto` (una transacción) |
| Dos solicitudes simultáneas con la misma cédula registran un solo voto | `SELECT ... FOR UPDATE` en `VotanteRepository.obtener_para_votar` |
| Cada acción administrativa queda en la bitácora, en la misma transacción | Services de votación, partido, candidato y usuario |
| Solo el administrador escribe; el testigo solo consulta | `requiere_admin` y `requiere_usuario` (`app/auth.py`) |
| El testigo ve resultados solo de votaciones cerradas | `ResultadosService.calcular` |
