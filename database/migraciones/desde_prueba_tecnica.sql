-- =====================================================================
-- Migración: base de la prueba técnica (4 tablas) -> esquema v2.1 (8 tablas)
-- Autor: Leonardo Rodríguez Salas · Bases de datos
--
-- Origen:  partidos, candidatos, votos, votantes (rama main, create_all).
-- Destino: votacion, partido, inscripcion, candidato, votante, voto,
--          usuario, bitacora (database/01_ddl.sql).
--
-- Orden de ejecución sobre la base que ya tiene datos:
--   1. pg_dump de respaldo (recomendado).
--   2. \i database/01_ddl.sql                       (crea las tablas nuevas, vacías)
--   3. \i database/migraciones/desde_prueba_tecnica.sql   (este archivo)
--   4. \i database/02_vistas.sql
--
-- Qué hace:
--   · Crea una votación cerrada, "Votación de la prueba técnica", que agrupa
--     todos los datos anteriores, e inscribe en ella a todos los partidos.
--   · Conserva los id de partidos, candidatos y votos, y la hora de cada voto.
--   · candidatos.numero era texto ("01A"); ahora es un entero positivo. Los
--     números que no son enteros válidos (o que se repiten al convertirlos)
--     reciben el siguiente número libre de su partido. Al final se listan.
--   · votantes.hora_registro desaparece: el padrón ya no vence por tiempo.
--   · Las tablas antiguas NO se borran: pasan al esquema respaldo_prueba_tecnica.
--   · Todo va en una transacción: si una comprobación falla, no cambia nada.
-- =====================================================================

-- Detiene psql en el primer error (la transacción se deshace completa).
\set ON_ERROR_STOP on

BEGIN;

-- ---------------------------------------------------------------------
-- 0. Comprobaciones previas: los datos antiguos deben cumplir las
--    restricciones nuevas. Si alguna falla, la migración se detiene.
-- ---------------------------------------------------------------------
DO $$
DECLARE
    n INTEGER;
BEGIN
    IF to_regclass('public.partidos') IS NULL THEN
        RAISE EXCEPTION 'No se encontraron las tablas de la prueba técnica (partidos, candidatos, votos, votantes).';
    END IF;

    IF EXISTS (SELECT 1 FROM votacion) OR EXISTS (SELECT 1 FROM partido) THEN
        RAISE EXCEPTION 'Las tablas nuevas ya tienen datos. Ejecute 01_ddl.sql antes de migrar.';
    END IF;

    SELECT count(*) INTO n FROM votantes WHERE cedula !~ '^[0-9]{6,10}$';
    IF n > 0 THEN
        RAISE EXCEPTION '% cédula(s) no cumplen chk_votante_cedula (6 a 10 dígitos). Revíselas con: SELECT cedula FROM votantes WHERE cedula !~ ''^[0-9]{6,10}$'';', n;
    END IF;

    SELECT count(*) INTO n FROM partidos WHERE char_length(btrim(nombre)) = 0
        OR (logo_url IS NOT NULL AND logo_url !~* '^(https?://|/static/logos/)');
    IF n > 0 THEN
        RAISE EXCEPTION '% partido(s) tienen nombre vacío o un logo_url que no cumple chk_partido_logo_url.', n;
    END IF;

    SELECT count(*) INTO n FROM candidatos WHERE char_length(btrim(nombre)) = 0 OR char_length(nombre) > 120;
    IF n > 0 THEN
        RAISE EXCEPTION '% candidato(s) tienen nombre vacío o de más de 120 caracteres.', n;
    END IF;

    SELECT count(*) INTO n FROM votos vo JOIN candidatos c ON c.id = vo.candidato_id
    WHERE vo.partido_id <> c.partido_id;
    IF n > 0 THEN
        RAISE EXCEPTION '% voto(s) tienen un candidato de otro partido; fk_voto_candidato los rechazaría.', n;
    END IF;
END $$;

-- ---------------------------------------------------------------------
-- 1. Votación que agrupa los datos de la prueba técnica
-- ---------------------------------------------------------------------
INSERT INTO votacion (nombre, fecha_inicio, fecha_cierre, estado)
SELECT 'Votación de la prueba técnica',
       COALESCE(MIN(hora_voto)::timestamp, NOW()::timestamp),
       COALESCE(MAX(hora_voto)::timestamp, NOW()::timestamp) + INTERVAL '1 minute',
       'cerrada'
FROM votos;

-- ---------------------------------------------------------------------
-- 2. Partidos (conservan su id) e inscripción en la votación
-- ---------------------------------------------------------------------
INSERT INTO partido (id, nombre, logo_url)
SELECT id, nombre, logo_url FROM partidos;

INSERT INTO inscripcion (votacion_id, partido_id, fecha_inscripcion)
SELECT v.id, p.id, v.fecha_inicio
FROM partido p
CROSS JOIN votacion v
WHERE v.nombre = 'Votación de la prueba técnica';

-- ---------------------------------------------------------------------
-- 3. Candidatos: numero de texto a entero positivo, sin repetir en su partido
-- ---------------------------------------------------------------------
INSERT INTO candidato (id, votacion_id, partido_id, numero, nombre)
WITH base AS (
    SELECT c.id, c.partido_id, c.nombre,
           CASE WHEN c.numero ~ '^[0-9]{1,9}$' THEN NULLIF(c.numero::integer, 0) END AS n
    FROM candidatos c
), marcado AS (
    -- Se conserva el primer candidato de cada número; los repetidos se renumeran.
    SELECT b.*,
           CASE WHEN b.n IS NOT NULL
                 AND row_number() OVER (PARTITION BY b.partido_id, b.n ORDER BY b.id) = 1
                THEN b.n END AS n_valido
    FROM base b
), numerado AS (
    SELECT m.*,
           COALESCE(max(m.n_valido) OVER (PARTITION BY m.partido_id), 0) AS maximo,
           row_number() OVER (PARTITION BY m.partido_id, (m.n_valido IS NULL) ORDER BY m.id) AS orden
    FROM marcado m
)
SELECT nu.id, v.id, nu.partido_id, COALESCE(nu.n_valido, nu.maximo + nu.orden), nu.nombre
FROM numerado nu
CROSS JOIN votacion v
WHERE v.nombre = 'Votación de la prueba técnica';

-- ---------------------------------------------------------------------
-- 4. Padrón y votos (los votos conservan su id y su hora)
-- ---------------------------------------------------------------------
INSERT INTO votante (votacion_id, cedula, estado)
SELECT v.id, vt.cedula, vt.estado
FROM votantes vt
CROSS JOIN votacion v
WHERE v.nombre = 'Votación de la prueba técnica';

INSERT INTO voto (id, votacion_id, partido_id, candidato_id, fecha_hora)
SELECT vo.id, v.id, vo.partido_id, vo.candidato_id, vo.hora_voto::timestamp
FROM votos vo
CROSS JOIN votacion v
WHERE v.nombre = 'Votación de la prueba técnica';

-- ---------------------------------------------------------------------
-- 5. Las secuencias continúan después del id más alto copiado
-- ---------------------------------------------------------------------
SELECT setval(pg_get_serial_sequence('partido', 'id'),   COALESCE((SELECT max(id) FROM partido), 0) + 1,   false);
SELECT setval(pg_get_serial_sequence('candidato', 'id'), COALESCE((SELECT max(id) FROM candidato), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('voto', 'id'),      COALESCE((SELECT max(id) FROM voto), 0) + 1,      false);

-- ---------------------------------------------------------------------
-- 6. Verificación: ningún registro se pierde
-- ---------------------------------------------------------------------
DO $$
BEGIN
    IF (SELECT count(*) FROM partido)   <> (SELECT count(*) FROM partidos)
    OR (SELECT count(*) FROM candidato) <> (SELECT count(*) FROM candidatos)
    OR (SELECT count(*) FROM votante)   <> (SELECT count(*) FROM votantes)
    OR (SELECT count(*) FROM voto)      <> (SELECT count(*) FROM votos) THEN
        RAISE EXCEPTION 'Los conteos de origen y destino no coinciden; no se aplica ningún cambio.';
    END IF;

    IF (SELECT count(*) FROM votante WHERE estado = 'voto') <> (SELECT count(*) FROM voto) THEN
        RAISE WARNING 'Votantes con estado "voto" (%) y votos (%) no coinciden en los datos de origen.',
            (SELECT count(*) FROM votante WHERE estado = 'voto'), (SELECT count(*) FROM voto);
    END IF;
END $$;

-- ---------------------------------------------------------------------
-- 7. Candidatos a los que se les asignó un número nuevo (para revisar)
-- ---------------------------------------------------------------------
SELECT ca.id, ca.nombre, ca.numero AS numero_anterior, cn.numero AS numero_nuevo
FROM candidatos ca
JOIN candidato cn ON cn.id = ca.id
WHERE ca.numero <> cn.numero::text
ORDER BY ca.partido_id, ca.id;

-- ---------------------------------------------------------------------
-- 8. Las tablas antiguas se guardan como respaldo, fuera del esquema public
-- ---------------------------------------------------------------------
CREATE SCHEMA IF NOT EXISTS respaldo_prueba_tecnica;
ALTER TABLE votos      SET SCHEMA respaldo_prueba_tecnica;
ALTER TABLE votantes   SET SCHEMA respaldo_prueba_tecnica;
ALTER TABLE candidatos SET SCHEMA respaldo_prueba_tecnica;
ALTER TABLE partidos   SET SCHEMA respaldo_prueba_tecnica;

COMMIT;
