-- =====================================================================
-- Sistema electoral multivotación — vistas (versión 2)
-- Autor: Leonardo Rodríguez Salas · Bases de datos
-- Ejecutar DESPUÉS de 01_ddl.sql.
-- Se puede ejecutar varias veces: borra las vistas antes de crearlas.
--
-- Para qué sirven:
--   1. Resolver las preguntas de negocio (Tabla 7) sin repetir los JOIN.
--   2. Mostrar a cada actor solo lo que puede ver: ninguna vista expone
--      cédulas, hashes de contraseña ni la relación votante-voto.
-- Convención: vw_ nombre de la vista.
-- =====================================================================

DROP VIEW IF EXISTS vw_resultados_partido;
DROP VIEW IF EXISTS vw_resultados_candidato;
DROP VIEW IF EXISTS vw_participacion;
DROP VIEW IF EXISTS vw_oferta_electoral;
DROP VIEW IF EXISTS vw_bitacora_detalle;
DROP VIEW IF EXISTS vw_usuario_publico;

-- ---------------------------------------------------------------------
-- 1. Votos por partido en cada votación (P-01, P-03 · RF-13, RF-14)
--    Combina inscripcion, votacion, partido y voto. Parte de inscripcion
--    (LEFT JOIN a voto) para que un partido inscrito sin votos aparezca con 0.
--    Usada en GET /resultados?votacion_id= y, con una subconsulta, en
--    GET /resultados/ganadores (ver 04_consultas.sql).
-- ---------------------------------------------------------------------
CREATE VIEW vw_resultados_partido AS
SELECT v.id      AS votacion_id,
       v.nombre  AS votacion,
       v.estado,
       p.id      AS partido_id,
       p.nombre  AS partido,
       COUNT(vo.id) AS votos
FROM inscripcion i
JOIN votacion v     ON v.id = i.votacion_id
JOIN partido p      ON p.id = i.partido_id
LEFT JOIN voto vo   ON vo.votacion_id = i.votacion_id
                   AND vo.partido_id  = i.partido_id
GROUP BY v.id, v.nombre, v.estado, p.id, p.nombre;

-- ---------------------------------------------------------------------
-- 2. Votos por candidato en cada votación (P-02 · RF-13)
--    Combina candidato, votacion, partido y voto (LEFT JOIN: candidatos sin
--    votos aparecen con 0). Usada en GET /resultados?votacion_id=.
-- ---------------------------------------------------------------------
CREATE VIEW vw_resultados_candidato AS
SELECT v.id      AS votacion_id,
       v.nombre  AS votacion,
       v.estado,
       p.id      AS partido_id,
       p.nombre  AS partido,
       c.id      AS candidato_id,
       c.numero,
       c.nombre  AS candidato,
       COUNT(vo.id) AS votos
FROM candidato c
JOIN votacion v    ON v.id = c.votacion_id
JOIN partido p     ON p.id = c.partido_id
LEFT JOIN voto vo  ON vo.candidato_id = c.id
GROUP BY v.id, v.nombre, v.estado, p.id, p.nombre, c.id, c.numero, c.nombre;

-- ---------------------------------------------------------------------
-- 3. Participación de cada votación, sin cédulas (P-04 · RF-15 · RNF-02)
--    SUBCONSULTAS en el SELECT: para cada votación v, cada subconsulta
--    escalar correlacionada (WHERE ... = v.id) cuenta filas de otra tabla:
--    habilitados y votaron en votante, votos_emitidos en voto. Con JOIN y
--    GROUP BY, unir votante y voto a la vez multiplicaría las filas; las
--    subconsultas cuentan cada tabla por separado.
--    votos_emitidos debe ser igual a votaron: sirve para auditar (RNF-02).
--    Usada en GET /votaciones/{id}/participacion.
-- ---------------------------------------------------------------------
CREATE VIEW vw_participacion AS
SELECT v.id     AS votacion_id,
       v.nombre AS votacion,
       v.estado,
       (SELECT COUNT(*) FROM votante vt WHERE vt.votacion_id = v.id)                       AS habilitados,
       (SELECT COUNT(*) FROM votante vt WHERE vt.votacion_id = v.id AND vt.estado = 'voto') AS votaron,
       (SELECT COUNT(*) FROM voto vo    WHERE vo.votacion_id = v.id)                       AS votos_emitidos,
       ROUND(100.0 * (SELECT COUNT(*) FROM votante vt WHERE vt.votacion_id = v.id AND vt.estado = 'voto')
             / NULLIF((SELECT COUNT(*) FROM votante vt WHERE vt.votacion_id = v.id), 0), 1) AS porcentaje
FROM votacion v;

-- ---------------------------------------------------------------------
-- 4. Tarjetón de las votaciones abiertas (RF-09 · guía del votante)
--    Combina votacion, inscripcion, partido y candidato: partidos inscritos
--    y, si los tienen, sus candidatos. Usada en GET /tarjeton (público).
-- ---------------------------------------------------------------------
CREATE VIEW vw_oferta_electoral AS
SELECT v.id           AS votacion_id,
       v.nombre       AS votacion,
       v.fecha_cierre,
       p.id           AS partido_id,
       p.nombre       AS partido,
       p.logo_url,
       c.id           AS candidato_id,
       c.numero,
       c.nombre       AS candidato
FROM votacion v
JOIN inscripcion i    ON i.votacion_id = v.id
JOIN partido p        ON p.id = i.partido_id
LEFT JOIN candidato c ON c.votacion_id = i.votacion_id
                     AND c.partido_id  = i.partido_id
WHERE v.estado = 'abierta';

-- ---------------------------------------------------------------------
-- 5. Bitácora legible: con nombre de usuario y de votación (P-08, P-09 · RF-17)
--    Combina bitacora, usuario y votacion (LEFT JOIN: los registros sin
--    votación también salen). Usada en GET /bitacora.
-- ---------------------------------------------------------------------
CREATE VIEW vw_bitacora_detalle AS
SELECT b.id,
       b.fecha_hora,
       u.nombre_usuario AS usuario,
       u.rol,
       b.accion,
       b.entidad,
       b.votacion_id,
       v.nombre AS votacion,
       b.detalle
FROM bitacora b
JOIN usuario u       ON u.id = b.usuario_id
LEFT JOIN votacion v ON v.id = b.votacion_id;

-- ---------------------------------------------------------------------
-- 6. Usuarios sin el hash de la contraseña (P-10 · RNF-03)
--    Para consultas directas en pgAdmin; la API no la usa (sus respuestas
--    ya omiten el hash).
-- ---------------------------------------------------------------------
CREATE VIEW vw_usuario_publico AS
SELECT id,
       nombre_usuario,
       rol,
       fecha_creacion,
       fecha_vencimiento,
       (fecha_vencimiento IS NULL OR fecha_vencimiento > NOW()) AS vigente
FROM usuario;
