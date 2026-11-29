-- =====================================================================
-- Sistema electoral multivotación — datos de prueba
-- Autor: Leonardo Rodríguez Salas · Bases de datos
-- Ejecutar DESPUÉS de 01_ddl.sql. Cada tabla tiene al menos 5 filas.
-- Solo para desarrollo: Docker lo carga al crear la base local.
-- 
-- =====================================================================

INSERT INTO votacion (nombre, fecha_inicio, fecha_cierre, estado) VALUES
('Elección Junta de Acción Comunal Chapinero 2026', '2026-03-08 08:00', '2026-03-08 16:00', 'cerrada'),
('Elección Consejo Estudiantil Facultad de Ingeniería 2026', '2026-05-20 07:00', '2026-05-21 19:00', 'cerrada'),
('Elección Representante Gremial de Taxistas 2026', '2026-10-19 08:00', '2026-10-25 18:00', 'abierta'),
('Elección Junta Directiva Cooperativa Ahorro Futuro 2026', '2026-11-15 08:00', '2026-11-15 17:00', 'borrador'),
('Elección Personero Colegio Distrital Los Andes 2026', '2026-12-01 07:00', '2026-12-01 12:00', 'borrador');

-- El partido 6 (Unión Cívica Independiente) queda sin inscribir a propósito.
INSERT INTO partido (nombre, logo_url) VALUES
('Movimiento Ciudadano Horizonte', 'https://ejemplo.org/logos/horizonte.png'),
('Alianza Comunitaria Raíces', 'https://ejemplo.org/logos/raices.png'),
('Partido Renovación Social', NULL),
('Frente Estudiantil Unido', 'https://ejemplo.org/logos/feu.png'),
('Coalición Progreso Local', NULL),
('Unión Cívica Independiente', NULL);

-- Hashes de ejemplo (no corresponden a contraseñas reales).
INSERT INTO usuario (nombre_usuario, contrasena_hash, rol, fecha_creacion, fecha_vencimiento) VALUES
('admin.leonardo',   '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzE$hashDeEjemplo01', 'administrador', '2026-01-10 09:00', NULL),
('admin.registro',   '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzI$hashDeEjemplo02', 'administrador', '2026-01-15 10:30', NULL),
('testigo.mrojas',   '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzM$hashDeEjemplo03', 'testigo',       '2026-03-01 08:00', '2026-03-09 23:59'),
('testigo.jcastro',  '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzQ$hashDeEjemplo04', 'testigo',       '2026-05-15 08:00', '2026-05-22 23:59'),
('testigo.lmendez',  '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzU$hashDeEjemplo05', 'testigo',       '2026-10-15 08:00', '2026-10-26 23:59'),
('testigo.aparra',   '$argon2id$v=19$m=65536,t=3,p=4$ZWplbXBsbzY$hashDeEjemplo06', 'testigo',       '2026-10-16 08:00', '2026-11-16 23:59');

INSERT INTO inscripcion (votacion_id, partido_id, fecha_inscripcion) VALUES
(1, 1, '2026-02-01 09:00'), (1, 2, '2026-02-01 09:10'), (1, 3, '2026-02-02 11:00'),
(2, 4, '2026-04-20 10:00'), (2, 5, '2026-04-21 15:00'),
(3, 1, '2026-10-01 08:30'), (3, 3, '2026-10-01 09:00'), (3, 5, '2026-10-02 14:00'),
(4, 2, '2026-10-10 10:00'), (4, 5, '2026-10-11 16:00');

-- Ids generados en este orden: 1 Ana, 2 Carlos, 3 Luz, 4 Jorge, 5 Valentina,
-- 6 Santiago, 7 Daniela, 8 Hernán, 9 Martha, 10 Óscar, 11 Paola.
INSERT INTO candidato (votacion_id, partido_id, numero, nombre) VALUES
(1, 1, 1, 'Ana María Gómez Rojas'),
(1, 1, 2, 'Carlos Andrés Pérez Lugo'),
(1, 2, 1, 'Luz Marina Castro Díaz'),
(1, 3, 1, 'Jorge Iván Morales Peña'),
(2, 4, 1, 'Valentina Herrera Ruiz'),
(2, 4, 2, 'Santiago Ortiz Molina'),
(2, 5, 1, 'Daniela Rincón Vargas'),
(3, 1, 1, 'Hernán Darío Suárez León'),
(3, 3, 1, 'Martha Lucía Cárdenas Gil'),
(3, 5, 1, 'Óscar Fernando Niño Salas'),
(4, 2, 1, 'Paola Andrea Quintero Mesa');

-- Votantes. La cédula 1012345678 está en las votaciones 1 y 3 (una vez en cada una).
-- Los votantes con estado 'voto' coinciden en número con los votos de cada votación.
INSERT INTO votante (votacion_id, cedula, estado) VALUES
(1, '1012345678', 'voto'), (1, '52987654', 'voto'), (1, '79456123', 'voto'),
(1, '1023456789', 'voto'), (1, '41234567', 'voto'), (1, '80123987', 'voto'),
(1, '1032456781', 'voto'), (1, '39876543', 'pendiente'),
(2, '1001234567', 'voto'), (2, '1002345678', 'voto'), (2, '1003456789', 'voto'),
(2, '1004567890', 'voto'), (2, '1005678901', 'voto'), (2, '1006789012', 'bloqueado'),
(3, '1012345678', 'voto'), (3, '79888111', 'voto'), (3, '19456789', 'voto'),
(3, '80999222', 'pendiente'), (3, '1098765432', 'pendiente'), (3, '71234890', 'pendiente'),
(4, '43567123', 'pendiente'), (4, '1015678234', 'pendiente'), (4, '52111333', 'pendiente'),
(4, '1020333444', 'pendiente'), (4, '79222555', 'pendiente');

-- Votos. Carlos (2), Santiago (6) y Paola (11) no reciben votos a propósito.
INSERT INTO voto (votacion_id, partido_id, candidato_id, fecha_hora) VALUES
(1, 1, 1,    '2026-03-08 08:15'), (1, 1, 1,    '2026-03-08 09:40'),
(1, 1, 1,    '2026-03-08 11:05'), (1, 2, 3,    '2026-03-08 10:20'),
(1, 2, 3,    '2026-03-08 13:45'), (1, 3, 4,    '2026-03-08 14:30'),
(1, 1, NULL, '2026-03-08 15:10'),
(2, 4, 5,    '2026-05-20 08:05'), (2, 4, 5,    '2026-05-20 12:30'),
(2, 5, 7,    '2026-05-20 16:45'), (2, 5, 7,    '2026-05-21 09:15'),
(2, 4, NULL, '2026-05-21 17:20'),
(3, 1, 8,    '2026-10-19 08:20'), (3, 3, 9,    '2026-10-19 10:05'),
(3, 5, 10,   '2026-10-19 11:50');

INSERT INTO bitacora (usuario_id, votacion_id, fecha_hora, accion, entidad, detalle) VALUES
(1, 1,    '2026-02-01 08:30', 'crear',          'votacion',    'Se creó la votación en estado borrador'),
(1, 1,    '2026-02-02 11:00', 'inscribir',      'inscripcion', 'Partido Renovación Social inscrito'),
(1, 1,    '2026-03-08 07:55', 'cambiar_estado', 'votacion',    'borrador -> abierta'),
(1, 1,    '2026-03-08 16:01', 'cambiar_estado', 'votacion',    'abierta -> cerrada'),
(2, 2,    '2026-04-20 09:45', 'crear',          'votacion',    'Se creó la votación en estado borrador'),
(2, 2,    '2026-05-20 06:58', 'cambiar_estado', 'votacion',    'borrador -> abierta'),
(2, 2,    '2026-05-21 19:02', 'cambiar_estado', 'votacion',    'abierta -> cerrada'),
(1, NULL, '2026-10-15 08:00', 'crear',          'usuario',     'Cuenta de testigo testigo.lmendez'),
(1, 3,    '2026-10-19 07:58', 'cambiar_estado', 'votacion',    'borrador -> abierta'),
(2, 4,    '2026-10-10 09:30', 'crear',          'votacion',    'Se creó la votación en estado borrador');
