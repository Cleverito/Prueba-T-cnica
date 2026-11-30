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

El código se sube desde tu PC con la CLI de Railway (`railway up`), usando la carpeta descargada en el paso 2. Desplegar desde GitHub exige que la cuenta de Railway tenga GitHub conectado para elegir la rama, y una cuenta de GitHub solo puede estar conectada a una cuenta de Railway. Si la tuya ya lo está en otra cuenta, Railway solo puede usar `main` y no esta rama.

Instala la CLI una vez, en **Símbolo del sistema** (cmd, no PowerShell; requiere Node.js):

```
npm i -g @railway/cli
```

```
railway login --browserless
```

Abre el enlace que muestra en el navegador donde tienes la sesión de Railway y confirma el código.

1. En el proyecto: **+ New → Empty Service** y llámalo `backend`. El servicio de la base debe llamarse `Postgres` (su nombre por defecto) para que funcione la referencia `${{Postgres.DATABASE_URL}}`.
2. **Antes de subir el código**, en **Variables → Raw Editor** pega esto (sin comillas) y pulsa **Update Variables**:

   ```
   DATABASE_URL=${{Postgres.DATABASE_URL}}
   JWT_SECRET_KEY=TU_CLAVE
   JWT_MINUTOS_EXPIRACION=60
   ENVIRONMENT=production
   PORT=8000
   ```

   Sin `DATABASE_URL` y `JWT_SECRET_KEY` la API no arranca (`config.py` las exige). Para generar la clave en PowerShell:

   ```
   $b = New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); [Convert]::ToBase64String($b)
   ```

3. En cmd, dentro de la carpeta `backend`:

   ```
   cd C:/Users/Leo/Downloads/Prueba-T-cnica-proyecto-bases-de-datos/backend
   ```

   ```
   railway link
   ```

   Elige el proyecto, `production` y el servicio `backend`.

   ```
   railway up --detach
   ```

4. Cuando el despliegue esté **ACTIVE**: **Settings → Networking → Generate Domain**, puerto **8000**.
5. Comprueba `https://backend-xxxx.up.railway.app/health` y `https://backend-xxxx.up.railway.app/tarjeton` (debe mostrar la votación abierta de los datos de prueba).

Si cambias variables después de desplegar, vuelve a ejecutar `railway up --detach`: el despliegue activo sigue usando las variables con las que arrancó.

## 4. Desplegar el frontend

1. **+ New → Empty Service** y llámalo `frontend`.
2. **Variables → Raw Editor**, antes de subir el código (React incrusta la dirección al compilar; el `Dockerfile` la declara con `ARG`):

   ```
   REACT_APP_API_URL=https://backend-xxxx.up.railway.app
   PORT=3000
   ```

3. En cmd, desde la carpeta `backend`:

   ```
   cd ..\frontend
   ```

   ```
   railway link
   ```

   Elige el servicio `frontend`.

   ```
   railway up --detach
   ```

4. **Settings → Networking → Generate Domain**, puerto **3000**.

## 5. Permitir el frontend en el backend (CORS)

En el backend agrega `FRONTEND_URL=https://frontend-xxxx.up.railway.app` (sin barra final) y vuelve a desplegarlo desde la carpeta `backend` con `railway up --detach`.

## 6. Crear tu cuenta de administrador

Los administradores no se crean desde la API. En Railway abre **backend → Console** (una terminal dentro del contenedor) y ejecuta:

```
python -m app.crear_admin --usuario TU_USUARIO
```

El comando pide la contraseña dos veces sin mostrarla y guarda solo su hash Argon2id. Usa **solo letras y números**: la consola web puede no transmitir bien los caracteres que en el teclado español se escriben con AltGr o tilde, y como no se ven, la contraseña guardada no coincide con la que crees. Si cargaste `03_datos.sql`, el nombre debe ser distinto de los que trae (`admin.leonardo`, `admin.registro`, `testigo.*`).

Para cambiar la contraseña de una cuenta existente, viendo lo que escribes (borra la pantalla con `clear` al terminar):

```
python -c "from app.database import SessionLocal; from app.models.usuario import Usuario; from app.security import hash_contrasena; c=input('Nueva contrasena: '); assert len(c)>=8, 'Minimo 8 caracteres'; db=SessionLocal(); u=db.query(Usuario).filter_by(nombre_usuario='TU_USUARIO').one(); u.contrasena_hash=hash_contrasena(c); db.commit(); print('Contrasena actualizada para', u.nombre_usuario)"
```

Ese cambio no queda en la bitácora: es mantenimiento directo, no una acción de la aplicación.

## 7. Comprobar

1. Abre el frontend → **Ingresar** con tu usuario de administrador.
2. En **Votaciones** deben aparecer las 5 de los datos de prueba (si cargaste `03_datos.sql`).
3. En **Testigos**, crea un testigo para mostrar la vista de solo lectura.
4. Swagger del backend: `https://backend-xxxx.up.railway.app/docs` (botón **Authorize**).

## Notas

- Despliegue con `railway up`: no hay despliegue automático. Si el código cambia, descarga de nuevo la rama y repite `railway up --detach` en cada carpeta.
- Los logos que se suben se guardan en el disco del contenedor del backend: se pierden si el servicio se vuelve a desplegar. Para conservarlos, agrega un **Volume** montado en `/app/static/logos`.
- Si quieres empezar de cero, vuelve a ejecutar los tres `\i` del paso 2: `01_ddl.sql` borra y recrea todo. Las cuentas de usuario también se borran; repite el paso 6.
- Los usuarios de `03_datos.sql` tienen hashes de ejemplo y no pueden iniciar sesión; son solo datos de muestra.
