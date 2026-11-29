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
--    Parte de inscripcion para que un partido sin votos aparezca con 0.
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
--    votos_emitidos debe ser igual a votaron: sirve para auditar.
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
--    Partidos inscritos y, si los tienen, sus candidatos.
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
-- ---------------------------------------------------------------------
CREATE VIEW vw_usuario_publico AS
SELECT id,
       nombre_usuario,
       rol,
       fecha_creacion,
       fecha_vencimiento,
       (fecha_vencimiento IS NULL OR fecha_vencimiento > NOW()) AS vigente
FROM usuario;
