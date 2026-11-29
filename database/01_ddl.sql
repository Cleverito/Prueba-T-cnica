-- =====================================================================
-- Sistema electoral multivotación — DDL (versión 2.1)
-- Autor: Leonardo Rodríguez Salas · Bases de datos
-- Motor: PostgreSQL. Ejecutable desde cero: borra en orden inverso a las
-- dependencias y crea en orden de dependencia. Solo contiene el DDL; las
-- vistas están en 02_vistas.sql y los datos de prueba en 03_datos.sql.
--
-- Cambios respecto a la versión 2 del Entregable 3:
--   · Sección 0: borra primero las vistas, para que el script se pueda
--     volver a ejecutar cuando 02_vistas.sql ya está cargado.
--   · chk_partido_logo_url acepta también /static/logos/..., la ruta con
--     la que la API guarda los logos que se suben.
--
-- Convención de nombres de CONSTRAINT:
--   pk_  clave primaria      fk_  clave foránea     uq_  UNIQUE
--   chk_ CHECK               idx_ índice
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Vistas que dependen de las tablas (se recrean en 02_vistas.sql)
-- ---------------------------------------------------------------------
DROP VIEW IF EXISTS vw_resultados_partido;
DROP VIEW IF EXISTS vw_resultados_candidato;
DROP VIEW IF EXISTS vw_participacion;
DROP VIEW IF EXISTS vw_oferta_electoral;
DROP VIEW IF EXISTS vw_bitacora_detalle;
DROP VIEW IF EXISTS vw_usuario_publico;

-- ---------------------------------------------------------------------
-- 1. Borrado en orden: primero las tablas hijas, al final las padres
-- ---------------------------------------------------------------------
DROP TABLE IF EXISTS bitacora;
DROP TABLE IF EXISTS voto;
DROP TABLE IF EXISTS votante;
DROP TABLE IF EXISTS candidato;
DROP TABLE IF EXISTS inscripcion;
DROP TABLE IF EXISTS usuario;
DROP TABLE IF EXISTS partido;
DROP TABLE IF EXISTS votacion;

-- ---------------------------------------------------------------------
-- 2. Tablas padre (sin claves foráneas)
-- ---------------------------------------------------------------------

CREATE TABLE votacion (
    id            SERIAL       NOT NULL,
    nombre        VARCHAR(120) NOT NULL,
    fecha_inicio  TIMESTAMP    NOT NULL,
    fecha_cierre  TIMESTAMP    NOT NULL,
    estado        VARCHAR(10)  NOT NULL DEFAULT 'borrador',
    CONSTRAINT pk_votacion         PRIMARY KEY (id),
    CONSTRAINT uq_votacion_nombre  UNIQUE (nombre),
    CONSTRAINT chk_votacion_nombre CHECK (char_length(btrim(nombre)) > 0),
    CONSTRAINT chk_votacion_fechas CHECK (fecha_cierre > fecha_inicio),
    CONSTRAINT chk_votacion_estado CHECK (estado IN ('borrador', 'abierta', 'cerrada'))
);

CREATE TABLE partido (
    id        SERIAL       NOT NULL,
    nombre    VARCHAR(100) NOT NULL,
    logo_url  VARCHAR(255),
    CONSTRAINT pk_partido          PRIMARY KEY (id),
    CONSTRAINT uq_partido_nombre   UNIQUE (nombre),
    CONSTRAINT chk_partido_nombre  CHECK (char_length(btrim(nombre)) > 0),
    -- Logo externo (http/https) o subido a la API (/static/logos/...).
    CONSTRAINT chk_partido_logo_url CHECK (logo_url IS NULL OR logo_url ~* '^(https?://|/static/logos/)')
);

CREATE TABLE usuario (
    id                 SERIAL       NOT NULL,
    nombre_usuario     VARCHAR(50)  NOT NULL,
    contrasena_hash    VARCHAR(255) NOT NULL,
    rol                VARCHAR(15)  NOT NULL,
    fecha_creacion     TIMESTAMP    NOT NULL DEFAULT NOW(),
    fecha_vencimiento  TIMESTAMP,
    CONSTRAINT pk_usuario                 PRIMARY KEY (id),
    CONSTRAINT uq_usuario_nombre_usuario  UNIQUE (nombre_usuario),
    CONSTRAINT chk_usuario_nombre_usuario CHECK (nombre_usuario ~ '^[A-Za-z0-9._-]{4,50}$'),
    CONSTRAINT chk_usuario_hash           CHECK (char_length(contrasena_hash) >= 20),
    CONSTRAINT chk_usuario_rol            CHECK (rol IN ('administrador', 'testigo')),
    -- Los testigos vencen después de creados; los administradores no vencen.
    CONSTRAINT chk_usuario_vencimiento    CHECK (
        (rol = 'testigo' AND fecha_vencimiento IS NOT NULL
                         AND fecha_vencimiento > fecha_creacion)
     OR (rol = 'administrador' AND fecha_vencimiento IS NULL)
    )
);

-- ---------------------------------------------------------------------
-- 3. Tabla intermedia (resuelve la relación N:M votación - partido)
-- ---------------------------------------------------------------------

CREATE TABLE inscripcion (
    votacion_id        INTEGER   NOT NULL,
    partido_id         INTEGER   NOT NULL,
    fecha_inscripcion  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_inscripcion PRIMARY KEY (votacion_id, partido_id),
    CONSTRAINT fk_inscripcion_votacion FOREIGN KEY (votacion_id)
        REFERENCES votacion (id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_inscripcion_partido FOREIGN KEY (partido_id)
        REFERENCES partido (id) ON DELETE RESTRICT ON UPDATE RESTRICT
);

-- ---------------------------------------------------------------------
-- 4. Tablas hijas
-- ---------------------------------------------------------------------

CREATE TABLE candidato (
    id           SERIAL       NOT NULL,
    votacion_id  INTEGER      NOT NULL,
    partido_id   INTEGER      NOT NULL,
    numero       INTEGER      NOT NULL,
    nombre       VARCHAR(120) NOT NULL,
    CONSTRAINT pk_candidato PRIMARY KEY (id),
    -- El número no se repite dentro del mismo partido en la misma votación.
    CONSTRAINT uq_candidato_numero UNIQUE (votacion_id, partido_id, numero),
    -- Permite que voto verifique que su candidato es del mismo partido y votación.
    CONSTRAINT uq_candidato_id_votacion_partido UNIQUE (id, votacion_id, partido_id),
    CONSTRAINT chk_candidato_numero CHECK (numero > 0),
    CONSTRAINT chk_candidato_nombre CHECK (char_length(btrim(nombre)) > 0),
    -- El partido del candidato debe estar inscrito en esa votación.
    CONSTRAINT fk_candidato_inscripcion FOREIGN KEY (votacion_id, partido_id)
        REFERENCES inscripcion (votacion_id, partido_id) ON DELETE CASCADE ON UPDATE RESTRICT
);

CREATE TABLE votante (
    votacion_id  INTEGER     NOT NULL,
    cedula       VARCHAR(15) NOT NULL,
    estado       VARCHAR(10) NOT NULL DEFAULT 'pendiente',
    -- Una cédula se registra una sola vez por votación.
    CONSTRAINT pk_votante PRIMARY KEY (votacion_id, cedula),
    CONSTRAINT chk_votante_cedula CHECK (cedula ~ '^[0-9]{6,10}$'),
    CONSTRAINT chk_votante_estado CHECK (estado IN ('pendiente', 'voto', 'bloqueado')),
    CONSTRAINT fk_votante_votacion FOREIGN KEY (votacion_id)
        REFERENCES votacion (id) ON DELETE CASCADE ON UPDATE RESTRICT
);

-- El voto NO tiene ninguna columna que lo relacione con el votante (secreto del voto).
CREATE TABLE voto (
    id            SERIAL    NOT NULL,
    votacion_id   INTEGER   NOT NULL,
    partido_id    INTEGER   NOT NULL,
    candidato_id  INTEGER,
    fecha_hora    TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_voto PRIMARY KEY (id),
    -- El partido votado debe estar inscrito en la votación.
    CONSTRAINT fk_voto_inscripcion FOREIGN KEY (votacion_id, partido_id)
        REFERENCES inscripcion (votacion_id, partido_id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    -- Si hay candidato, debe ser de ese partido y de esa votación.
    CONSTRAINT fk_voto_candidato FOREIGN KEY (candidato_id, votacion_id, partido_id)
        REFERENCES candidato (id, votacion_id, partido_id) ON DELETE RESTRICT ON UPDATE RESTRICT
);

CREATE TABLE bitacora (
    id           SERIAL      NOT NULL,
    usuario_id   INTEGER     NOT NULL,
    votacion_id  INTEGER,
    fecha_hora   TIMESTAMP   NOT NULL DEFAULT NOW(),
    accion       VARCHAR(50) NOT NULL,
    entidad      VARCHAR(30) NOT NULL,
    detalle      TEXT,
    CONSTRAINT pk_bitacora PRIMARY KEY (id),
    CONSTRAINT chk_bitacora_accion CHECK (accion IN
        ('crear', 'modificar', 'eliminar', 'inscribir', 'cambiar_estado', 'revocar')),
    CONSTRAINT chk_bitacora_entidad CHECK (entidad IN
        ('votacion', 'partido', 'inscripcion', 'candidato', 'votante', 'usuario')),
    CONSTRAINT fk_bitacora_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuario (id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_bitacora_votacion FOREIGN KEY (votacion_id)
        REFERENCES votacion (id) ON DELETE SET NULL ON UPDATE RESTRICT
);

-- ---------------------------------------------------------------------
-- 5. Índices sobre claves foráneas que ninguna restricción ya cubre
--    (aceleran los JOIN y la verificación de ON DELETE)
-- ---------------------------------------------------------------------
CREATE INDEX idx_inscripcion_partido ON inscripcion (partido_id);
CREATE INDEX idx_voto_inscripcion    ON voto (votacion_id, partido_id);
CREATE INDEX idx_voto_candidato      ON voto (candidato_id);
CREATE INDEX idx_bitacora_usuario    ON bitacora (usuario_id);
CREATE INDEX idx_bitacora_votacion   ON bitacora (votacion_id);
