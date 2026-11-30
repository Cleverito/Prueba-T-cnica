-- =====================================================================
-- Sistema electoral multivotación — consultas con subconsulta
-- Autor: Leonardo Rodríguez Salas · Bases de datos
-- Ejecutar DESPUÉS de 01_ddl.sql, 02_vistas.sql y 03_datos.sql.
-- Solo contiene consultas (SELECT): no modifica la base.
--
-- Subconsultas que usa la API (requerimiento R3):
--   1. GET /resultados/ganadores  -> subconsulta correlacionada en el WHERE
--                                    (abajo; el código está en
--                                    backend/app/services/resultados_service.py).
--   2. GET /votaciones/{id}/participacion -> subconsultas escalares en el
--                                    SELECT de la vista vw_participacion
--                                    (02_vistas.sql, vista 3).
-- =====================================================================


-- ---------------------------------------------------------------------
-- SUBCONSULTA: partido ganador de cada votación cerrada (P-03).
-- Usada en GET /resultados/ganadores.
--
-- Para cada fila de vw_resultados_partido (votos por partido en cada
-- votación), la subconsulta correlacionada del WHERE calcula el máximo de
-- votos de ESA votación (r2.votacion_id = r.votacion_id). La fila se queda
-- solo si su partido alcanzó ese máximo; si dos partidos empatan, salen
-- los dos. Solo votaciones cerradas (nadie ve resultados antes del cierre)
-- y con votos > 0: una votación cerrada sin votos no tiene ganador.
-- ---------------------------------------------------------------------
SELECT r.votacion_id, r.votacion, r.partido_id, r.partido, r.votos
FROM vw_resultados_partido r
WHERE r.estado = 'cerrada'
  AND r.votos > 0
  AND r.votos = (SELECT MAX(r2.votos)
                 FROM vw_resultados_partido r2
                 WHERE r2.votacion_id = r.votacion_id)
ORDER BY r.votacion_id, r.partido;
