# Despliegue de la rama `proyecto-bases-de-datos` en Railway

Esta guía crea un despliegue **aparte** de la demo de la prueba técnica (rama `main`). Tiene su propia base de datos, su backend y su frontend, así que no toca nada de lo que ya está publicado.

Resultado: tres servicios en un proyecto nuevo de Railway.

| Servicio | Origen | Qué hace |
|---|---|---|
| Postgres | Plantilla de PostgreSQL de Railway | La base de datos (esquema v2.1, vistas y triggers) |
| backend | Este repositorio, rama `proyecto-bases-de-datos`, carpeta `/backend` | La API (FastAPI) |
| frontend | Este repositorio, rama `proyecto-bases-de-datos`, carpeta `/frontend` | La interfaz (React) |

El orden importa: la API no crea tablas al arrancar, así que **la base se carga antes de desplegar el backend**.

---

## 1. Crear el proyecto y la base de datos

1. En Railway, crea un proyecto nuevo y agrega una base de datos **PostgreSQL**.
2. Abre el servicio Postgres → pestaña **Variables** y copia el valor de `DATABASE_PUBLIC_URL`. Tiene esta forma:

   ```
   postgresql://postgres:CONTRASEÑA@HOST.proxy.rlwy.net:PUERTO/railway
   ```

   Si no aparece, activa el acceso público en **Settings → Networking**.

## 2. Cargar el esquema desde tu PC con psql

Descarga el repositorio en la rama `proyecto-bases-de-datos` (en GitHub: botón **Code → Download ZIP**, con la rama seleccionada) y descomprímelo, por ejemplo en `C:/Users/Leo/Downloads/Prueba-T-cnica-proyecto-bases-de-datos` (GitHub nombra así la carpeta del ZIP de una rama).

Abre **SQL Shell (psql)** y, en lugar de aceptar los valores por defecto, escribe los datos de la URL anterior:

| Pregunta de psql | Valor |
|---|---|
| Server | `HOST.proxy.rlwy.net` |
| Database | `railway` |
| Port | `PUERTO` |
| Username | `postgres` |
| Contraseña | `CONTRASEÑA` |

Luego ejecuta, en este orden:

```
\encoding UTF8
\i C:/Users/Leo/Downloads/Prueba-T-cnica-proyecto-bases-de-datos/database/01_ddl.sql
\i C:/Users/Leo/Downloads/Prueba-T-cnica-proyecto-bases-de-datos/database/02_vistas.sql
\i C:/Users/Leo/Downloads/Prueba-T-cnica-proyecto-bases-de-datos/database/03_datos.sql
\dt
```

`03_datos.sql` es opcional, pero conviene para la sustentación: deja votaciones cerradas con resultados, una abierta y bitácora de ejemplo. `\dt` debe listar las 8 tablas.

## 3. Desplegar el backend

1. En el proyecto: **New → GitHub Repo** → `Cleverito/Prueba-T-cnica`.
2. Railway nombra el servicio como el repositorio; **cámbiale el nombre a `backend`** (los comandos de esta guía usan ese nombre). El servicio de la base debe llamarse `Postgres`, que es su nombre por defecto: así funciona la referencia `${{Postgres.DATABASE_URL}}`.
3. En el servicio → **Settings**:
   - **Source**: rama `proyecto-bases-de-datos`.
   - **Root Directory**: `/backend` (Railway usa el `Dockerfile` de esa carpeta).
4. Pestaña **Variables**:

   | Variable | Valor |
   |---|---|
   | `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` (referencia al servicio Postgres; usa la red privada) |
   | `JWT_SECRET_KEY` | Una clave aleatoria propia (ver abajo) |
   | `JWT_MINUTOS_EXPIRACION` | `60` |
   | `ENVIRONMENT` | `production` |
   | `FRONTEND_URL` | Se completa en el paso 5 |

   Para generar `JWT_SECRET_KEY` en Windows PowerShell:

   ```
   $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b)
   ```

5. **Settings → Networking → Generate Domain**. Anota la dirección, por ejemplo `https://backend-xxxx.up.railway.app`.
6. Comprueba que responde: `https://backend-xxxx.up.railway.app/health`.

## 4. Desplegar el frontend

1. **New → GitHub Repo** → el mismo repositorio, otra vez. Cámbiale el nombre a `frontend`.
2. **Settings**: rama `proyecto-bases-de-datos`, **Root Directory** `/frontend`.
3. **Variables**: `REACT_APP_API_URL` = la dirección del backend, sin barra final (`https://backend-xxxx.up.railway.app`). React la incrusta al compilar, por eso el `Dockerfile` la declara con `ARG`.
4. **Settings → Networking → Generate Domain**. Anota la dirección del frontend.

## 5. Permitir el frontend en el backend (CORS)

En el backend, define `FRONTEND_URL` con la dirección del frontend (`https://frontend-xxxx.up.railway.app`, sin barra final). Railway vuelve a desplegar el servicio.

## 6. Crear tu cuenta de administrador

Los administradores no se crean desde la API. Hay dos formas de ejecutar el comando:

**A. Dentro del contenedor del backend (Railway CLI).** Instala la CLI de Railway, inicia sesión y vincula el proyecto:

```
railway login
railway link
railway ssh --service backend
```

Ya dentro del contenedor:

```
python -m app.crear_admin
```

El comando pide el usuario y la contraseña (no la muestra en pantalla) y guarda solo su hash Argon2id. Si cargaste `03_datos.sql`, usa un nombre distinto de los que ya trae (`admin.leonardo`, `admin.registro`, `testigo.*`), porque el nombre de usuario es único.

**B. Desde tu PC con Python.** En **Símbolo del sistema** (cmd, no PowerShell), dentro de la carpeta `backend` del repositorio:

```
pip install -r requirements.txt
set DATABASE_URL=postgresql://postgres:CONTRASEÑA@HOST.proxy.rlwy.net:PUERTO/railway
set JWT_SECRET_KEY=cualquier-valor-local
python -m app.crear_admin
```

`JWT_SECRET_KEY` solo hace falta para que la configuración cargue; el comando no firma tokens.

## 7. Comprobar

1. Abre el frontend → **Ingresar** con tu usuario de administrador.
2. En **Votaciones** deben aparecer las 5 de los datos de prueba (si cargaste `03_datos.sql`).
3. En **Testigos**, crea un testigo para mostrar la vista de solo lectura.
4. Swagger del backend: `https://backend-xxxx.up.railway.app/docs` (botón **Authorize**).

## Notas

- Los logos que se suben se guardan en el disco del contenedor del backend: se pierden si el servicio se vuelve a desplegar. Para conservarlos, agrega un **Volume** montado en `/app/static/logos`.
- Si quieres empezar de cero, vuelve a ejecutar los tres `\i` del paso 2: `01_ddl.sql` borra y recrea todo. Las cuentas de usuario también se borran; repite el paso 6.
- Los usuarios de `03_datos.sql` tienen hashes de ejemplo y no pueden iniciar sesión; son solo datos de muestra.
