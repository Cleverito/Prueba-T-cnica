# Decisiones de diseño

Este documento explica el *por qué* detrás de las decisiones no obvias del proyecto. La mayoría de proyectos académicos muestran qué se hizo; este documento existe para mostrar qué alternativas se descartaron y por qué.

## 1. ¿Por qué SQL (PostgreSQL) y no NoSQL?

El dominio depende de relaciones con integridad referencial fuerte (candidato → partido, voto → candidato/partido) y de transacciones ACID — un voto no puede quedar registrado a medias. Las consultas más frecuentes (conteos, agregaciones por partido/candidato) son exactamente el caso de uso donde `JOIN` y `GROUP BY` superan a las bases NoSQL. NoSQL habría tenido sentido para escenarios de escritura masiva en tiempo real o esquemas altamente variables — ninguno de los dos aplica aquí.

## 2. ¿Por qué el voto puede ser a candidato o directo a partido?

Se decidió permitir ambas modalidades desde el inicio del diseño, reflejando sistemas electorales reales donde existe tanto el voto a un candidato como el voto en blanco/por lista. Esto llevó a que `Voto.candidato_id` sea opcional mientras que `Voto.partido_id` es siempre obligatorio — incluso cuando hay candidato, porque el partido es derivable y se necesita para las agregaciones de `/resultados`.

## 3. ¿Cómo se garantiza la consistencia candidato↔partido del voto?

La regla "si hay candidato, el partido del voto debe coincidir con el partido real de ese candidato" se garantiza en dos capas:

1. **En el backend**, en su forma más fuerte: en lugar de "validar y rechazar si no coincide", `VotoService` **deriva** el `partido_id` del candidato y nunca acepta ese valor del cliente cuando hay `candidato_id`. Además comprueba que el candidato sea de la misma votación.
2. **En la base de datos**, con la FK compuesta `fk_voto_candidato`: `(candidato_id, votacion_id, partido_id)` debe existir en `candidato`, apoyada en `uq_candidato_id_votacion_partido`.

En la versión anterior se descartó un trigger porque el backend era el único punto de entrada a la base. La FK compuesta resuelve lo mismo sin trigger: es una restricción declarativa, visible en el diccionario de datos, y la base rechaza el dato inconsistente aunque alguien escriba directamente con SQL (lo comprueba `test_la_base_rechaza_voto_con_candidato_de_otro_partido`).

## 4. ¿Por qué el voto es inmutable y no se puede listar?

Permitir editar o borrar un voto ya registrado comprometería la integridad de cualquier proceso electoral: nadie debería poder alterar un voto después del hecho. Esta decisión rompe deliberadamente la simetría del CRUD genérico que sí aplica a `Partido` y `Candidato`; es una excepción consciente, no una omisión. Se garantiza en dos capas: la API no tiene `PUT`/`DELETE` en `/votos`, y el trigger `trg_voto_inmutable` rechaza cualquier `UPDATE` o `DELETE` en la tabla, aunque se use SQL directo.

Tampoco existe `GET /votos`: según el documento del proyecto (Tabla 3), el administrador y el testigo consultan únicamente resultados agregados. Un listado de votos individuales con su hora no aporta nada que los resultados no den y abre la puerta a correlaciones con la participación. `test_voto_no_tiene_endpoint_put_ni_delete_ni_listado` falla si alguien agrega esas rutas.

## 5. ¿Por qué no existe relación entre `Voto` y `Votante`?

Esta es la decisión central del diseño en torno al secreto del voto. El sistema necesita verificar que una cédula no vote dos veces en una votación, pero **no** necesita (ni debe) poder rastrear qué votó una cédula específica. La solución fue desacoplar completamente ambas tablas: `Votante` solo registra si una cédula ya votó (un estado), `Voto` solo registra qué se votó (sin ninguna referencia a quién). No existe ninguna clave foránea entre ambas, y esta ausencia es intencional, no un olvido; la verifica un test (`test_listar_votos_no_expone_cedula`).

Se reconoce una limitación: la correlación temporal entre el cambio de estado del votante y la inserción del voto podría, en teoría, inferirse a partir de timestamps de logs del servidor. Resolver esto a nivel criptográfico (recibos sin coerción, *receipt-freeness*) excede el alcance de un proyecto académico, pero se documenta como limitación conocida.

## 6. ¿Por qué el padrón se registra por votación antes de votar?

En la versión anterior cualquier cédula se registraba sola al primer intento de verificación. Con varias votaciones independientes eso ya no basta: cada votación tiene su propio padrón de personas habilitadas. Ahora el administrador registra las cédulas en `POST /votaciones/{id}/votantes` (RF-08) y `POST /votantes/verificar` solo consulta, nunca registra.

La clave primaria compuesta `pk_votante (votacion_id, cedula)` permite que una misma cédula esté en el padrón de varias votaciones, pero solo una vez en cada una. El padrón (cédulas y estado) solo lo consulta el administrador; el testigo ve la participación como conteos (`vw_participacion`). En una versión anterior el padrón no se listaba por ninguna vía; el punto 26 explica por qué ahora sí y qué se cambió para que siga siendo seguro.

## 7. ¿Qué significan los estados del votante y por qué ya no hay bloqueo por tiempo?

El votante puede estar `pendiente`, `voto` o `bloqueado`. La versión anterior bloqueaba de forma "perezosa" una cédula que se registraba sola y no votaba en 5 minutos, usando `hora_registro`. Ese mecanismo existía porque cualquiera podía registrar una cédula; con un padrón cargado por el administrador deja de ser necesario, así que se retiraron `hora_registro` y la variable `TIEMPO_LIMITE_VOTO_MINUTOS`.

El estado `bloqueado` lo asigna el administrador con `PUT /votaciones/{id}/votantes/{cedula}` para inhabilitar una cédula que aún no ha votado; con el mismo endpoint la vuelve a `pendiente`. El estado `voto` no se puede asignar a mano: solo lo pone el registro del voto (RN-13).

## 8. ¿Por qué un "voto nulo" por doble marcación no se modela en la base de datos?

En una papeleta física, marcar dos candidatos invalida el voto porque el papel no impone restricciones de selección. En esta interfaz web, el frontend usa controles de selección única (ej. radio buttons), por lo que es físicamente imposible que el usuario envíe dos selecciones a la vez — el problema se previene en la interfaz, no se modela como un estado adicional en `Voto`. Añadir esa columna sería complejidad sin función, dado que nunca se activaría con una interfaz bien construida.

Una cédula habilitada que no llega a votar tampoco genera una fila en `Voto`: simplemente queda `pendiente` en el padrón. Generar una fila de "voto nulo" correlacionada con una cédula específica reintroduciría el problema de trazabilidad que el diseño completo busca evitar (ver punto 5).

## 9. ¿Por qué `numero` de candidato es entero y su unicidad es por partido y votación?

En la versión anterior `numero` era texto para admitir formatos como `"01A"`. En el esquema del curso pasó a `INTEGER` con `chk_candidato_numero (numero > 0)`: el número del tarjetón es un entero, y así la base puede validarlo y ordenarlo. La migración convierte los números existentes y asigna el siguiente número libre a los que no son enteros válidos (los lista al final para revisarlos).

La unicidad es `uq_candidato_numero (votacion_id, partido_id, numero)`: el candidato #3 del Partido A y el #3 del Partido B coexisten, y el mismo partido puede volver a usar el #3 en otra votación.

## 10. ¿Por qué cada clave foránea tiene un `ON DELETE` distinto?

En la versión anterior todas las FK eran `RESTRICT`. Con la entidad votación eso impedía borrar incluso una votación en borrador mal creada. Ahora cada FK tiene un comportamiento elegido por su significado de negocio (tabla completa en [`modelo_datos.md`](modelo_datos.md#claves-foráneas-y-su-comportamiento)):

- **RESTRICT** donde el hijo es un registro importante o histórico: votos, bitácora, partidos inscritos.
- **CASCADE** donde el hijo no tiene sentido sin el padre: inscripciones, candidatos y padrón de una votación.
- **SET NULL** solo en `bitacora.votacion_id`: el registro de auditoría sobrevive a la votación.

Las cascadas se detienen en los votos: si una votación tiene votos, `fk_voto_inscripcion` rechaza el borrado completo. Además, todas las FK tienen `ON UPDATE RESTRICT` explícito en vez del `NO ACTION` por defecto.

## 11. ¿Por qué el logo del partido se guarda como archivo en disco y no como binario en la base de datos?

PostgreSQL no está optimizado para almacenar archivos binarios grandes: guardarlos como `BYTEA` infla la base de datos, ralentiza backups y obliga a traer el binario completo en consultas que no lo necesitan. Se optó por el patrón estándar de la industria: el archivo vive en disco (`static/logos/`), y la base de datos solo guarda la ruta (`logo_url`). `chk_partido_logo_url` acepta tanto una URL externa `http(s)://` como una ruta `/static/logos/` de un archivo subido. El logo además es opcional al crear el partido — puede asociarse después mediante un endpoint dedicado (`PATCH /partidos/{id}/logo`).

## 12. ¿Por qué se descartó el patrón Prototype para la creación de entidades?

Se evaluó explícitamente el patrón Prototype para la creación de `Partido`, `Candidato`, `Voto` y `Votante`. Se descartó porque Prototype resuelve un problema que no existe en este dominio: clonar una instancia ya configurada cuando construirla desde cero es costoso. Las entidades del sistema son simples (pocos campos, sin estado complejo previo que valga la pena clonar), y no hay un caso de uso de negocio donde "clonar una entidad existente" tenga sentido — cada candidato o voto tiene identidad propia desde el principio.

En su lugar, se aplicó un **Factory Method** puntual en `VotoService._construir_voto()`, que centraliza la única decisión de creación que sí varía genuinamente según el tipo de entrada: cómo construir un voto según si llegó con `candidato_id` (el partido se deriva) o con `partido_id` directo (voto sin candidato).

## 13. ¿Por qué Docker para desarrollo local y Railway para la demo?

Docker garantiza que cualquiera que clone el repositorio reproduzca exactamente el mismo entorno (mismo PostgreSQL, misma configuración), sin depender de un servicio externo durante el desarrollo activo. Railway se usa en paralelo para tener una URL pública desplegada, de forma que un evaluador pueda probar el sistema sin instalar nada localmente. El mismo `Dockerfile` del backend se reutiliza para ambos entornos.

## 14. Nota sobre las ramas del repositorio

El repositorio nació como solución de una prueba técnica y hoy tiene tres ramas:

- **`main`**: la solución de la prueba técnica (4 tablas), desplegada en Railway.
- **`feature/enunciado-base`**: la misma solución ajustada al enunciado literal de la prueba, sin control de identidad del votante.
- **`proyecto-bases-de-datos`**: la evolución para el proyecto final del curso de Bases de datos (Universidad Distrital): sistema multivotación con 8 tablas, restricciones nombradas, FK con lógica de negocio y vistas. Las demás ramas no se modifican.

## 15. ¿Por qué el esquema vive en scripts SQL y no en `create_all` de SQLAlchemy?

Antes, `Base.metadata.create_all` creaba las tablas al arrancar la API. Tenía dos problemas: no modifica tablas que ya existen (los cambios del esquema nunca llegaban a una base con datos) y escondía el DDL dentro del código Python. Ahora la estructura vive en `sql/01_ddl.sql` y `sql/02_vistas.sql`, los mismos scripts que documenta el diccionario de datos del curso:

- Docker los ejecuta al crear la base por primera vez.
- Los tests los cargan antes de correr.
- Los cambios sobre una base existente van en `sql/migraciones/`.

Los modelos de SQLAlchemy solo mapean columnas para usarlas desde Python; no definen ni crean tablas. Se consideró Alembic, pero los scripts SQL dejan el DDL legible y evaluable como parte del curso.

## 16. ¿Por qué los tests usan PostgreSQL real y no SQLite?

La versión anterior probaba contra SQLite para no depender de Docker. El esquema actual usa FK compuestas, `CHECK` con expresiones regulares, vistas y `SELECT ... FOR UPDATE`, que SQLite no reproduce. Probar contra el mismo motor y el mismo DDL es lo que permite verificar las restricciones, por eso los tests usan una base aparte (`TEST_DATABASE_URL`) que vacían antes de cada caso. El costo es que necesitan un PostgreSQL disponible (el de Docker sirve).

## 17. ¿Cómo se evita que la misma cédula vote dos veces con solicitudes simultáneas?

Comprobar el estado del votante y luego insertar el voto deja una ventana: dos solicitudes simultáneas pueden leer `pendiente` a la vez. `VotanteRepository.obtener_para_votar` lee la fila con `SELECT ... FOR UPDATE`, que la bloquea hasta que termina la transacción del voto. La segunda solicitud espera y, al continuar, lee `voto` y es rechazada. `test_50_solicitudes_simultaneas_registran_un_solo_voto` lo verifica con 50 hilos; sin el bloqueo, la misma prueba registra decenas de votos.

## 18. ¿Por qué los resultados salen de vistas?

`GET /resultados` lee `vw_resultados_partido` y `vw_resultados_candidato` en lugar de armar el conteo en Python. Así el cálculo vive en un solo lugar, dentro de PostgreSQL, y las consultas del curso y la API usan exactamente la misma definición. Las vistas también sirven para mostrar a cada actor solo lo que puede ver: ninguna expone cédulas ni hashes de contraseña.

## 19. ¿Cómo se autentica y autoriza?

Con tokens JWT (PyJWT) y contraseñas con Argon2id (pwdlib), las librerías que recomienda la documentación de FastAPI. El token lleva el id y el rol del usuario y vence a los 60 minutos (RNF-03). En cada solicitud se vuelve a consultar el usuario en la base: así una cuenta revocada deja de funcionar de inmediato, aunque su token todavía no haya vencido. La clave de firma no tiene valor por defecto; vive en `JWT_SECRET_KEY` (RNF-05).

La autorización usa dos dependencias de FastAPI: `requiere_admin` en toda escritura y `requiere_usuario` en las consultas. El votante no tiene cuenta, así que solo `GET /tarjeton`, `POST /votantes/verificar` y `POST /votos` son públicos. Un test recorre todas las rutas de la aplicación y comprueba que cada escritura responda 401 sin token y 403 con token de testigo (RNF-04), de modo que una ruta nueva sin protección se detecta sola.

## 20. ¿Por qué el primer administrador se crea por consola?

Los administradores no se crean por la API (sería necesario un administrador para crear al primero). Se descartaron dos alternativas: crearlo al arrancar con usuario y contraseña en variables de entorno (la contraseña quedaría guardada en la configuración) y dejar uno con contraseña conocida en los datos de prueba (inseguro fuera de desarrollo). `python -m app.crear_admin` pide la contraseña sin mostrarla y solo guarda su hash.

## 21. ¿Por qué revocar un testigo es vencer su cuenta y no borrarla?

`fk_bitacora_usuario` es `RESTRICT`: la bitácora debe poder decir siempre quién hizo algo, y borrar cuentas lo impediría. Revocar pone `fecha_vencimiento` en la hora actual de la base; desde ese momento la cuenta no inicia sesión ni su token sirve, y la acción queda en la bitácora como `revocar`.

## 22. ¿Por qué la bitácora la escribe el backend y no un trigger?

La bitácora necesita saber qué usuario hizo cada acción, y ese dato viene del token, no de la base. Con un trigger habría que pasarlo a la sesión de PostgreSQL en cada transacción (`SET LOCAL`), una pieza más fácil de olvidar. En su lugar, cada Service agrega el registro a la misma transacción que la acción y confirma una sola vez: o quedan ambos, o ninguno. Para eso los repositorios hacen `flush()` y solo el Service hace `commit()`.

Dos reglas de privacidad: el voto no deja registro (registrarlo, con su hora, permitiría correlacionarlo con quien acababa de votar), y el registro de una cédula en el padrón no guarda el número, porque el testigo puede leer la bitácora y el padrón es solo del administrador.

## 23. ¿Por qué la inmutabilidad de votos y bitácora se protege con triggers?

La API ya no ofrece operaciones para cambiarlos, pero eso no impide que alguien con acceso a la base lo haga con SQL. Un `CHECK` no puede prohibir un `UPDATE` o un `DELETE`; un trigger `BEFORE UPDATE OR DELETE` sí. La única excepción es la acción `ON DELETE SET NULL` de `fk_bitacora_votacion`: al eliminar una votación en borrador, sus registros conservan todo menos el enlace, y el trigger verifica que ese sea el único cambio. El error usa el SQLSTATE 23001, de la familia de las violaciones de integridad, por lo que la API lo traduce como cualquier otra restricción.

## 24. ¿Por qué el padrón se carga en lote con `ON CONFLICT DO NOTHING`?

Un padrón real tiene cientos o miles de cédulas. Registrarlas una por una significaría una solicitud, una transacción y un registro de bitácora por cédula. `POST /votaciones/{id}/votantes/lote` las inserta en una sola sentencia:

```sql
INSERT INTO votante (votacion_id, cedula) VALUES (...), (...), ...
ON CONFLICT ON CONSTRAINT pk_votante DO NOTHING
RETURNING cedula;
```

La clave primaria compuesta `pk_votante` decide qué es un duplicado, y `RETURNING` dice cuáles se insertaron; las demás ya estaban. Las cédulas con formato inválido se filtran antes con la misma regla de `chk_votante_cedula`, para informar cuáles fallaron en vez de rechazar todo el lote. Todo ocurre en una transacción, con un solo registro en la bitácora que dice cuántas se agregaron, sin los números.

## 25. ¿Cómo se comunican al usuario las restricciones de la base?

Cuando una restricción de la base rechaza una escritura, la API responde con un mensaje legible (por ejemplo, para `chk_usuario_vencimiento`, "La fecha de vencimiento debe ser posterior al momento de crear la cuenta") y además entrega el nombre técnico en `detalles.restriccion`. Así la interfaz muestra un mensaje comprensible y, al mismo tiempo, queda trazable qué restricción del DDL actuó. Esto se ve, por ejemplo, al crear un testigo con una fecha de vencimiento pasada.

## 26. ¿Por qué nadie ve resultados antes del cierre?

Los lineamientos del curso piden CRUD completo en al menos cinco entidades, y el padrón (`votante`) es la entidad natural para completarlo: el administrador necesita consultar quién está habilitado, bloquear una cédula o retirarla si se registró por error. El problema era el secreto del voto. Si el administrador ve el padrón con sus estados y, al mismo tiempo, resultados parciales mientras la votación está abierta, puede consultar ambos antes y después de un voto: ve qué cédula pasó a `voto` y qué partido sumó uno, y deduce por quién votó esa persona.

Se cerró ese cruce por el lado de los resultados: con la votación abierta, `GET /resultados` responde 409 para todos los roles, como en una elección real, donde nadie conoce el conteo hasta el cierre. La participación sigue visible durante la jornada, pero solo como conteos (`vw_participacion`). El padrón queda solo para el administrador, y sus cambios se registran en la bitácora sin la cédula. Una cédula que ya votó no se puede bloquear ni retirar, y ningún cambio del padrón se permite con la votación cerrada.
