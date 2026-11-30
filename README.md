# Sistema Electoral

API REST para administrar varias votaciones independientes (multivotación): partidos, candidatos, padrón de votantes y votos de cada votación, con un flujo de votación que preserva el secreto del voto.

Lo usan tres actores: el **administrador**, que organiza las votaciones; el **testigo**, que las vigila en solo lectura con credenciales temporales; y el **votante**, que vota con su cédula sin tener cuenta. Backend en FastAPI + PostgreSQL, frontend en React, contenedorizado con Docker para desarrollo local y desplegado en Railway.

## Integrantes

- Leonardo Rodríguez Salas — código 20231020150 (proyecto individual)

Curso de Bases de datos, Universidad Distrital Francisco José de Caldas. Docente: René Alejandro Lobo Quintero.

> **Rama `proyecto-bases-de-datos`**: evolución del proyecto para el curso de Bases de datos (Universidad Distrital Francisco José de Caldas). Pasa de 4 a 8 tablas, con el esquema definido en scripts SQL (`sql/`). Incluye la base de datos, la API, la autenticación con JWT (roles administrador y testigo), la bitácora de auditoría y, en el frontend, el flujo del votante por votación, la guía del votante (chatbot de flujo guiado), el inicio de sesión y el panel del administrador (votaciones y sus estados, partidos inscritos, candidatos, padrón en lote, participación, resultados, bitácora y cuentas de testigo; el testigo lo ve en solo lectura). Nadie ve resultados antes de que la votación se cierre.

## Tabla de contenidos

- [Integrantes](#integrantes)
- [Características](#características)
- [Stack tecnológico](#stack-tecnológico)
- [Requisitos previos](#requisitos-previos)
- [Instalación](#instalación)
- [Diagrama entidad-relación](#diagrama-entidad-relación)
- [Endpoints](#endpoints)
- [Requerimientos funcionales](#requerimientos-funcionales)
- [Arquitectura](#arquitectura)
- [Tests](#tests)
- [Documentación adicional](#documentación-adicional)

## Ramas del repositorio

El proyecto nació como solución de una prueba técnica, que existe en dos versiones para verificar tanto el cumplimiento literal del enunciado como las mejoras añadidas sobre él. Una tercera rama lo adapta al proyecto final del curso de Bases de datos:

| Rama | Qué contiene |
|---|---|
| [`main`](../../tree/main) | **Solución completa.** Incluye todo lo del enunciado base, más el control de identidad del votante (verificación de cédula, bloqueo de doble voto, secreto del voto) como mejora justificada. Esta es la versión desplegada en Railway. |
| [`feature/enunciado-base`](../../tree/feature/enunciado-base) | **Solución ajustada al enunciado literal.** El registro de votos vincula únicamente candidato, partido y momento del voto, sin ningún control de identidad adicional. Útil para verificar el cumplimiento exacto de lo solicitado, sin elementos añadidos. |
| [`proyecto-bases-de-datos`](../../tree/proyecto-bases-de-datos) | **Proyecto final de Bases de datos.** Multivotación con 8 tablas (votación, partido, inscripción, candidato, votante, voto, usuario, bitácora), restricciones nombradas, claves foráneas con lógica de negocio, vistas y migración de los datos anteriores. |

La diferencia entre `main` y `feature/enunciado-base` es mínima y está concentrada: en `main`, el parámetro `cedula` de `POST /votos` activa un control de unicidad de voto; en `feature/enunciado-base`, ese parámetro no existe y el endpoint se limita exactamente a lo que el enunciado pide. El resto del sistema (modelo de datos, arquitectura, principios aplicados, frontend) es idéntico en ambas ramas. El razonamiento completo de esta decisión está en [`docs/decisiones_diseno.md`](docs/decisiones_diseno.md#nota-sobre-las-dos-ramas-del-repositorio).

## Características

- **Varias votaciones independientes**, cada una con su ciclo de estados (borrador → abierta → cerrada), sus partidos inscritos, sus candidatos, su padrón y su propio conteo.
- **CRUD completo** (GET lista, GET por id, POST, PUT, DELETE) de cinco entidades: votación, partido, candidato, votante (padrón) y usuario (testigo). Los partidos se inscriben en cada votación.
- **Registro de votos** a candidato específico o directo a partido (voto en blanco/por lista). El partido se deriva del candidato y la base de datos lo garantiza con una clave foránea compuesta.
- **Padrón por votación**: el administrador registra las cédulas habilitadas; cada cédula vota una sola vez por votación, incluso con solicitudes simultáneas (`SELECT ... FOR UPDATE`). No existe ninguna relación entre un votante y su voto.
- **Integridad en la propia base de datos**: restricciones nombradas (`pk_`, `uq_`, `chk_`, `fk_`), FK con `ON DELETE`/`ON UPDATE` explícitos según la lógica de negocio, e índices sobre las FK.
- **Resultados y participación desde vistas** de PostgreSQL, y el ganador de cada votación cerrada con una subconsulta correlacionada. Nadie ve resultados antes del cierre.
- **Autenticación JWT con roles**: el administrador gestiona todo; el testigo, con credenciales temporales, solo consulta (resultados únicamente de votaciones cerradas); el votante no tiene cuenta y solo ve el tarjetón, verifica su cédula y vota. Contraseñas con Argon2id.
- **Bitácora de auditoría** de cada acción administrativa, escrita en la misma transacción que la acción, y **votos y bitácora inmutables** también en la base (triggers).
- **Manejo de excepciones centralizado**, con formato de error consistente en toda la API, incluidas las violaciones de restricciones de la base.
- **166 tests automatizados** contra PostgreSQL real: reglas de negocio, restricciones de la base, concurrencia y garantías estructurales de diseño.

## Stack tecnológico

| Capa | Tecnología | Por qué |
|---|---|---|
| Backend | Python + FastAPI | Documentación interactiva automática (Swagger), validación de datos con Pydantic, tipado estático |
| Base de datos | PostgreSQL | Integridad referencial y transaccional fuerte, necesaria para un dominio electoral |
| Esquema | Scripts SQL (`sql/`) | El DDL, las vistas y las migraciones son la fuente de verdad, legibles y versionados |
| ORM | SQLAlchemy | Mapeo objeto-relacional de las tablas definidas en SQL |
| Frontend | React | Aplicación de página única (SPA) que consume la API vía JSON |
| Contenedores | Docker / Docker Compose | Entorno reproducible para desarrollo local |
| Despliegue | Railway | Demo accesible públicamente sin requerir instalación local |

Ver el razonamiento completo detrás de cada elección en [`docs/decisiones_diseno.md`](docs/decisiones_diseno.md).

## Arquitectura

El backend sigue una arquitectura en capas, donde cada capa tiene una única responsabilidad:

```
Routers (HTTP)  →  Services (reglas de negocio)  →  Repositories (acceso a datos)  →  PostgreSQL
```

- **Routers**: traducen HTTP a llamadas de Service. No contienen lógica de negocio.
- **Services**: contienen las reglas del dominio (ej. derivar el partido de un voto a partir del candidato).
- **Repositories**: únicos responsables de las consultas SQL/ORM.
- **Schemas (Pydantic)**: validan y dan forma a los datos de entrada/salida de la API, separados de los modelos de persistencia (SQLAlchemy).
- **Exceptions**: excepciones de dominio propias, traducidas a respuestas HTTP en un único punto centralizado.

Detalle completo en [`docs/api_specification.md`](docs/api_specification.md) y [`docs/modelo_datos.md`](docs/modelo_datos.md).

## Requisitos previos

| Herramienta | Versión | Para qué |
|---|---|---|
| Git | cualquiera reciente | Clonar el repositorio |
| Docker y Docker Compose | Docker 24+ | Opción A: levanta PostgreSQL y la API sin instalar nada más |
| PostgreSQL | 16 o superior (probado en 16 y 18) | Opción B, sin Docker |
| Python | 3.12 | Opción B: la API |
| Node.js | 20 | El frontend |

## Instalación

Pasos generales: clonar el repositorio → ejecutar los scripts de `sql/` → configurar la conexión (`.env`) → ejecutar la API y el frontend → crear el primer administrador.

### Opción A: Docker (desarrollo local)

En `.env` define `JWT_SECRET_KEY` con una clave propia (ver `.env.example`); la API no arranca sin ella.

```bash
# 1. Clonar el repositorio
git clone <url-del-repositorio>
cd sistema-electoral

# 2. Crear el archivo de variables de entorno
cp .env.example .env

# 3. Levantar la base de datos y el backend
docker-compose up --build
```

Al crear la base por primera vez, PostgreSQL ejecuta `sql/01_ddl.sql`, `02_vistas.sql` y `03_datos.sql` (datos de prueba). Si ya tenías un volumen de la versión anterior, recréalo para cargar el esquema nuevo (esto borra los datos locales):

```bash
docker-compose down -v
docker-compose up --build
```

Antes de usar la API, crea el primer administrador (pide la contraseña sin mostrarla):

```bash
docker exec -it electoral_backend python -m app.crear_admin
```

Una vez levantado:
- API y documentación interactiva (Swagger): http://localhost:8000/docs — usa el botón **Authorize** con el usuario y la contraseña del administrador
- Verificación de estado: http://localhost:8000/health

### Opción B: sin Docker

```bash
# 1. Clonar y entrar a la rama del curso
git clone https://github.com/Cleverito/Prueba-T-cnica.git
cd Prueba-T-cnica
git checkout proyecto-bases-de-datos

# 2. Crear la base y ejecutar los scripts de sql/ (en este orden)
createdb sistema_electoral
psql -d sistema_electoral -f sql/01_ddl.sql
psql -d sistema_electoral -f sql/02_vistas.sql
psql -d sistema_electoral -f sql/03_datos.sql      # datos de prueba (opcional)

# 3. Configurar la conexión: copiar .env.example a backend/.env y ajustar
#    DATABASE_URL=postgresql://usuario:clave@localhost:5432/sistema_electoral
#    JWT_SECRET_KEY=una-clave-larga-y-aleatoria

# 4. Ejecutar la API
cd backend
pip install -r requirements.txt
python -m app.crear_admin            # primer administrador
uvicorn app.main:app --reload        # http://localhost:8000/docs
```

`sql/04_consultas.sql` contiene, comentada, la consulta con subconsulta del endpoint de ganadores, para ejecutarla en pgAdmin.

### Migrar una base con datos de la versión anterior

Para conservar los datos de una base creada con la rama `main` (por ejemplo, la de Railway), sácale primero una copia con `pg_dump` y luego ejecuta, en este orden:

```bash
psql "$DATABASE_URL" -f sql/01_ddl.sql
psql "$DATABASE_URL" -f sql/migraciones/desde_prueba_tecnica.sql
psql "$DATABASE_URL" -f sql/02_vistas.sql
```

La migración agrupa los datos en una votación cerrada, conserva los id y deja las tablas antiguas en el esquema `respaldo_prueba_tecnica`. Si algún dato no cumple las restricciones nuevas, se detiene sin cambiar nada y explica cuál.

### Despliegue de esta rama

Para publicar esta rama con su propia base de datos (aparte de la demo de `main`), sigue [`docs/despliegue_railway.md`](docs/despliegue_railway.md).

### Demo de la rama `main` en Railway

La demo pública corresponde a la rama `main` (versión de la prueba técnica):
- **Frontend (interfaz de votación)**: https://empathetic-recreation-production-e891.up.railway.app
- **Backend — API y documentación interactiva (Swagger)**: https://prueba-t-cnica-production.up.railway.app/docs
- **Backend — Verificación de estado**: https://prueba-t-cnica-production.up.railway.app/health

### Frontend

```bash
cd frontend
npm install
npm start
```

El frontend espera la API en la URL definida por `REACT_APP_API_URL` (ver `.env.example`), por defecto `http://localhost:8000`.

## Diagrama entidad-relación

![Diagrama entidad-relación con las 8 tablas, sus columnas, tipos, PK, FK y cardinalidades](docs/imagenes/erd_relacional.png)

`votacion` y `partido` se relacionan N:M mediante la tabla intermedia `inscripcion`. Candidato y voto apuntan a `inscripcion` con claves foráneas compuestas, y voto además a `candidato` con `(candidato_id, votacion_id, partido_id)`, de modo que el candidato votado pertenece al mismo partido y votación. `voto` no tiene ninguna relación con `votante` (secreto del voto). El modelo conceptual en notación de Chen y el detalle de restricciones están en [`docs/modelo_datos.md`](docs/modelo_datos.md).

## Endpoints

| Método | URL | Descripción | Acceso |
|---|---|---|---|
| POST | `/auth/token` | Inicia sesión (formulario `username`, `password`) y devuelve un token JWT con el rol | Público |
| GET | `/auth/yo` | Datos de la cuenta que inició sesión, sin el hash | Admin, testigo |
| GET | `/usuarios` | Lista las cuentas (vista sin hash) | Admin |
| GET | `/usuarios/{id}` | Una cuenta por id | Admin |
| POST | `/usuarios/testigos` | Crea una cuenta de testigo con fecha de vencimiento | Admin |
| PUT | `/usuarios/{id}` | Cambia la fecha de vencimiento de un testigo | Admin |
| DELETE | `/usuarios/{id}` | Revoca un testigo (eliminación lógica: la cuenta vence ya) | Admin |
| GET | `/votaciones` | Lista las votaciones | Admin, testigo |
| GET | `/votaciones/{id}` | Una votación por id | Admin, testigo |
| POST | `/votaciones` | Crea una votación (nace en borrador) | Admin |
| PUT | `/votaciones/{id}` | Modifica nombre y fechas (solo en borrador) | Admin |
| DELETE | `/votaciones/{id}` | Elimina una votación en borrador (cascada a inscripciones, candidatos y padrón) | Admin |
| PATCH | `/votaciones/{id}/estado` | Cambia el estado: borrador → abierta → cerrada | Admin |
| GET | `/votaciones/{id}/partidos` | Partidos inscritos en la votación | Admin, testigo |
| POST | `/votaciones/{id}/partidos` | Inscribe un partido (solo en borrador) | Admin |
| DELETE | `/votaciones/{id}/partidos/{partido_id}` | Retira un partido inscrito (solo en borrador) | Admin |
| GET | `/votaciones/{id}/votantes` | Padrón de la votación (cédula y estado) | Admin |
| GET | `/votaciones/{id}/votantes/{cedula}` | Una cédula del padrón | Admin |
| POST | `/votaciones/{id}/votantes` | Agrega una cédula al padrón | Admin |
| PUT | `/votaciones/{id}/votantes/{cedula}` | Bloquea o desbloquea una cédula que no ha votado | Admin |
| DELETE | `/votaciones/{id}/votantes/{cedula}` | Retira una cédula que no ha votado | Admin |
| POST | `/votaciones/{id}/votantes/lote` | Agrega muchas cédulas en una transacción (`ON CONFLICT DO NOTHING`) | Admin |
| GET | `/votaciones/{id}/participacion` | Habilitados, votaron, votos emitidos y porcentaje (vista `vw_participacion`) | Admin, testigo |
| GET | `/partidos` | Lista los partidos | Admin, testigo |
| GET | `/partidos/{id}` | Un partido por id | Admin, testigo |
| POST | `/partidos` | Crea un partido | Admin |
| PUT | `/partidos/{id}` | Modifica un partido | Admin |
| DELETE | `/partidos/{id}` | Elimina un partido que no esté inscrito en ninguna votación | Admin |
| PATCH | `/partidos/{id}/logo` | Sube el logo del partido | Admin |
| GET | `/candidatos` | Lista los candidatos (filtrable con `?votacion_id=`) | Admin, testigo |
| GET | `/candidatos/{id}` | Un candidato por id | Admin, testigo |
| POST | `/candidatos` | Inscribe un candidato (votación en borrador, partido inscrito) | Admin |
| PUT | `/candidatos/{id}` | Modifica un candidato (solo en borrador) | Admin |
| DELETE | `/candidatos/{id}` | Elimina un candidato (solo en borrador) | Admin |
| GET | `/tarjeton` | Votaciones abiertas con partidos y candidatos (vista `vw_oferta_electoral`) | Público |
| POST | `/votantes/verificar` | Indica si una cédula puede votar en una votación | Público |
| POST | `/votos?cedula=` | Registra un voto (transacción con bloqueo de la fila del votante) | Público |
| GET | `/resultados?votacion_id=` | Votos por partido y candidato de una votación cerrada (vistas de resultados) | Admin, testigo |
| GET | `/resultados/ganadores` | Partido ganador de cada votación cerrada (subconsulta correlacionada) | Admin, testigo |
| GET | `/bitacora` | Registros de auditoría, filtrables por votación y usuario (vista `vw_bitacora_detalle`) | Admin, testigo |
| GET | `/health` | Estado de la API | Público |

Las escrituras requieren sesión de administrador, salvo verificar la cédula y votar. Especificación completa con cuerpos, status codes (200, 201, 404, 409, 400, 401, 403, 422) y formato de errores en [`docs/api_specification.md`](docs/api_specification.md).

## Requerimientos funcionales

Funcionalidades del dominio que van más allá de un CRUD (requerimiento R5 del curso):

| Funcionalidad | Qué hace | Endpoint | Tablas |
|---|---|---|---|
| Emitir un voto | Verifica que la votación esté abierta, bloquea la fila del votante (`SELECT ... FOR UPDATE`), exige que la cédula esté pendiente, inserta el voto sin ninguna referencia al votante y marca la cédula como `voto`, todo en una sola transacción. Dos solicitudes simultáneas con la misma cédula registran un solo voto. | `POST /votos?cedula=` | Lee `votacion`, `inscripcion`, `candidato`; modifica `votante` (UPDATE) y `voto` (INSERT) |
| Ciclo de estados de una votación | Solo permite avanzar borrador → abierta → cerrada. Con la votación abierta se aceptan votos y la oferta electoral queda fija; con la votación cerrada se publican los resultados. Cada cambio queda en la bitácora en la misma transacción. | `PATCH /votaciones/{id}/estado` | Modifica `votacion`; inserta en `bitacora` |
| Inscribir partidos y candidatos en una votación | Un partido se inscribe en cada votación (tabla intermedia de la relación N:M) y sus candidatos solo pueden pertenecer a un partido inscrito; ambos cambios solo se permiten en borrador. | `POST /votaciones/{id}/partidos`, `POST /candidatos` | Lee `votacion`, `partido`; inserta en `inscripcion`, `candidato` y `bitacora` |
| Cargar y administrar el padrón | Registra cientos de cédulas en una transacción (`INSERT ... ON CONFLICT DO NOTHING RETURNING`), informa las inválidas y las ya registradas, y permite bloquear o retirar una cédula mientras no haya votado. La bitácora no guarda las cédulas. | `POST /votaciones/{id}/votantes/lote`, `PUT`/`DELETE /votaciones/{id}/votantes/{cedula}` | Lee `votacion`; inserta, modifica o borra en `votante`; inserta en `bitacora` |
| Resultados y ganador de cada votación | Calcula los votos por partido y por candidato con vistas (`GROUP BY`/`COUNT`) y el partido ganador de cada votación cerrada con una subconsulta correlacionada; nadie ve resultados antes del cierre. | `GET /resultados?votacion_id=`, `GET /resultados/ganadores` | Lee `voto`, `inscripcion`, `partido`, `candidato`, `votacion` (vistas `vw_resultados_partido` y `vw_resultados_candidato`) |
| Testigos con credenciales temporales | El administrador crea cuentas de testigo con fecha de vencimiento, la cambia o la revoca; una cuenta vencida no inicia sesión y su token deja de servir. El testigo solo consulta. | `POST /usuarios/testigos`, `PUT`/`DELETE /usuarios/{id}`, `POST /auth/token` | Inserta y modifica en `usuario`; inserta en `bitacora` |
| Guía del votante (chatbot de flujo guiado) | Asistente con preguntas predefinidas que responde con los datos reales de las votaciones abiertas: partidos, candidatos y fecha de cierre. | `GET /tarjeton` | Lee `votacion`, `inscripcion`, `partido`, `candidato` (vista `vw_oferta_electoral`) |

## Tests

```bash
docker exec -it electoral_backend python3 -m pytest tests/ -v
```

Los tests corren contra PostgreSQL real, en una base aparte (`TEST_DATABASE_URL`, que se crea si no existe y se vacía en cada caso), cargando los mismos `sql/01_ddl.sql` y `02_vistas.sql`. Fuera de Docker, define `TEST_DATABASE_URL` apuntando a un PostgreSQL disponible.

166 tests cubren reglas de negocio (estados de la votación, unicidad compuesta, derivación de partido, padrón y doble voto), restricciones aplicadas por la propia base (FK compuestas, CHECK, cascadas), una prueba de concurrencia de 50 solicitudes simultáneas con la misma cédula, la matriz de permisos por rol en todas las rutas, la bitácora y garantías estructurales de diseño (ej. que el router de votos no registre `PUT`/`DELETE`).

## Evidencia de funcionamiento

Capturas de la versión de la prueba técnica corriendo en producción (Railway, rama `main`).

**API REST — documentación interactiva (Swagger)**

![Swagger mostrando los endpoints de Partidos y Candidatos](docs/imagenes/evidencia_swagger.png)

**Frontend — flujo de votación (verificación de cédula)**

![Pantalla de verificación de identidad antes de votar](docs/imagenes/evidencia_votar.png)

**Frontend — resultados agregados**

![Resultados con votos escrutados por partido y candidato](docs/imagenes/evidencia_resultados.png)

## Documentación adicional

- [`docs/modelo_datos.md`](docs/modelo_datos.md) — las 8 tablas, sus restricciones, claves foráneas, vistas y el diagrama en notación de Chen.
- [`sql/`](sql) — DDL (`01_ddl.sql`), vistas (`02_vistas.sql`), datos de prueba (`03_datos.sql`), consultas con subconsulta (`04_consultas.sql`) y migración.
- [`docs/api_specification.md`](docs/api_specification.md) — todos los endpoints con status codes y manejo de errores.
- [`docs/decisiones_diseno.md`](docs/decisiones_diseno.md) — el razonamiento detrás de cada decisión no obvia del proyecto (por qué Voto es inmutable, por qué no existe relación entre Voto y Votante, por qué cada FK tiene su `ON DELETE`, por qué el esquema vive en SQL, entre otras).
