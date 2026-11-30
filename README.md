# Sistema Electoral

API REST para administrar varias votaciones independientes (multivotación): partidos, candidatos, padrón de votantes y votos de cada votación, con un flujo de votación que preserva el secreto del voto.

Proyecto académico individual. Backend en FastAPI + PostgreSQL, frontend en React, contenedorizado con Docker para desarrollo local y desplegable en Railway para pruebas en vivo.

> **Rama `proyecto-bases-de-datos`**: evolución del proyecto para el curso de Bases de datos (Universidad Distrital Francisco José de Caldas). Pasa de 4 a 8 tablas, con el esquema definido en scripts SQL (`database/`). Incluye la base de datos, la API, la autenticación con JWT (roles administrador y testigo), la bitácora de auditoría y, en el frontend, el flujo del votante por votación, la guía del votante (chatbot de flujo guiado), el inicio de sesión y el panel del administrador (votaciones y sus estados, partidos inscritos, candidatos, padrón en lote, participación, resultados, bitácora y cuentas de testigo; el testigo lo ve en solo lectura y los resultados solo con la votación cerrada).

## Tabla de contenidos

- [Características](#características)
- [Stack tecnológico](#stack-tecnológico)
- [Arquitectura](#arquitectura)
- [Cómo ejecutar el proyecto](#cómo-ejecutar-el-proyecto)
- [Endpoints principales](#endpoints-principales)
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
- **CRUD completo** de votaciones, partidos y candidatos; los partidos se inscriben en cada votación.
- **Registro de votos** a candidato específico o directo a partido (voto en blanco/por lista). El partido se deriva del candidato y la base de datos lo garantiza con una clave foránea compuesta.
- **Padrón por votación**: el administrador registra las cédulas habilitadas; cada cédula vota una sola vez por votación, incluso con solicitudes simultáneas (`SELECT ... FOR UPDATE`). No existe ninguna relación entre un votante y su voto.
- **Integridad en la propia base de datos**: restricciones nombradas (`pk_`, `uq_`, `chk_`, `fk_`), FK con `ON DELETE`/`ON UPDATE` explícitos según la lógica de negocio, e índices sobre las FK.
- **Resultados y participación desde vistas** de PostgreSQL.
- **Autenticación JWT con roles**: el administrador gestiona todo; el testigo, con credenciales temporales, solo consulta (resultados únicamente de votaciones cerradas); el votante no tiene cuenta y solo ve el tarjetón, verifica su cédula y vota. Contraseñas con Argon2id.
- **Bitácora de auditoría** de cada acción administrativa, escrita en la misma transacción que la acción, y **votos y bitácora inmutables** también en la base (triggers).
- **Manejo de excepciones centralizado**, con formato de error consistente en toda la API, incluidas las violaciones de restricciones de la base.
- **142 tests automatizados** contra PostgreSQL real: reglas de negocio, restricciones de la base, concurrencia y garantías estructurales de diseño.

## Stack tecnológico

| Capa | Tecnología | Por qué |
|---|---|---|
| Backend | Python + FastAPI | Documentación interactiva automática (Swagger), validación de datos con Pydantic, tipado estático |
| Base de datos | PostgreSQL | Integridad referencial y transaccional fuerte, necesaria para un dominio electoral |
| Esquema | Scripts SQL (`database/`) | El DDL, las vistas y las migraciones son la fuente de verdad, legibles y versionados |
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

## Cómo ejecutar el proyecto

### Opción A: Docker (desarrollo local)

Requisitos: Docker y Docker Compose instalados. En `.env` define `JWT_SECRET_KEY` con una clave propia (ver `.env.example`); la API no arranca sin ella.

```bash
# 1. Clonar el repositorio
git clone <url-del-repositorio>
cd sistema-electoral

# 2. Crear el archivo de variables de entorno
cp .env.example .env

# 3. Levantar la base de datos y el backend
docker-compose up --build
```

Al crear la base por primera vez, PostgreSQL ejecuta `database/01_ddl.sql`, `02_vistas.sql` y `03_datos.sql` (datos de prueba). Si ya tenías un volumen de la versión anterior, recréalo para cargar el esquema nuevo (esto borra los datos locales):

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

### Migrar una base con datos de la versión anterior

Para conservar los datos de una base creada con la rama `main` (por ejemplo, la de Railway), sácale primero una copia con `pg_dump` y luego ejecuta, en este orden:

```bash
psql "$DATABASE_URL" -f database/01_ddl.sql
psql "$DATABASE_URL" -f database/migraciones/desde_prueba_tecnica.sql
psql "$DATABASE_URL" -f database/02_vistas.sql
```

La migración agrupa los datos en una votación cerrada, conserva los id y deja las tablas antiguas en el esquema `respaldo_prueba_tecnica`. Si algún dato no cumple las restricciones nuevas, se detiene sin cambiar nada y explica cuál.

### Despliegue de esta rama

Para publicar esta rama con su propia base de datos (aparte de la demo de `main`), sigue [`docs/despliegue_railway.md`](docs/despliegue_railway.md).

### Opción B: Demo desplegada en Railway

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

## Endpoints principales

| Recurso | Operaciones |
|---|---|
| `/auth` | `POST /token` (inicio de sesión), `GET /yo` |
| `/usuarios` | Solo administrador: listar, crear testigos, cambiar vencimiento, revocar |
| `/tarjeton` | GET público — votaciones abiertas con sus partidos y candidatos |
| `/bitacora` | GET — registros de auditoría (administrador y testigo) |
| `/votaciones` | GET, POST, PUT, DELETE; `PATCH /{id}/estado`; partidos inscritos en `/{id}/partidos`; padrón en `POST /{id}/votantes`; `GET /{id}/participacion` |
| `/partidos` | GET, POST, PUT, DELETE (CRUD completo); `PATCH /{id}/logo` |
| `/candidatos` | GET (filtrable por `votacion_id`), POST, PUT, DELETE |
| `/votos` | POST únicamente (público) — **inmutable y sin listado por diseño**, ver decisiones de diseño |
| `/votantes/verificar` | POST — indica si una cédula puede votar en una votación; nunca expone el padrón |
| `/resultados?votacion_id=` | GET — conteo de votos por partido y candidato de una votación |

Las consultas requieren sesión de administrador o testigo y las escrituras, de administrador (salvo verificar la cédula y votar). Especificación completa con roles, status codes y formato de errores en [`docs/api_specification.md`](docs/api_specification.md).

## Tests

```bash
docker exec -it electoral_backend python3 -m pytest tests/ -v
```

Los tests corren contra PostgreSQL real, en una base aparte (`TEST_DATABASE_URL`, que se crea si no existe y se vacía en cada caso), cargando los mismos `database/01_ddl.sql` y `02_vistas.sql`. Fuera de Docker, define `TEST_DATABASE_URL` apuntando a un PostgreSQL disponible.

142 tests cubren reglas de negocio (estados de la votación, unicidad compuesta, derivación de partido, padrón y doble voto), restricciones aplicadas por la propia base (FK compuestas, CHECK, cascadas), una prueba de concurrencia de 50 solicitudes simultáneas con la misma cédula, la matriz de permisos por rol en todas las rutas, la bitácora y garantías estructurales de diseño (ej. que el router de votos no registre `PUT`/`DELETE`).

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
- [`database/`](database) — DDL, vistas, datos de prueba y migración.
- [`docs/api_specification.md`](docs/api_specification.md) — todos los endpoints con status codes y manejo de errores.
- [`docs/decisiones_diseno.md`](docs/decisiones_diseno.md) — el razonamiento detrás de cada decisión no obvia del proyecto (por qué Voto es inmutable, por qué no existe relación entre Voto y Votante, por qué cada FK tiene su `ON DELETE`, por qué el esquema vive en SQL, entre otras).
