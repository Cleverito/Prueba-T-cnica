import { useCallback, useEffect, useState } from "react";
import { partidosApi, urlLogo } from "../services/api";
import { mensajeError } from "../utils/formato";

/**
 * Catálogo de partidos (solo administrador). Un partido existe una sola vez
 * y se inscribe en cada votación desde el detalle de la votación.
 * No se puede eliminar un partido inscrito en alguna votación
 * (fk_inscripcion_partido, ON DELETE RESTRICT).
 */
function PartidosPage() {
  const [partidos, setPartidos] = useState(null);
  const [nombreNuevo, setNombreNuevo] = useState("");
  const [edicion, setEdicion] = useState(null); // { id, nombre }
  const [error, setError] = useState(null);

  const cargar = useCallback(() => {
    partidosApi
      .listar()
      .then(setPartidos)
      .catch((err) => setError(mensajeError(err, "No se pudieron cargar los partidos.")));
  }, []);

  useEffect(cargar, [cargar]);

  async function ejecutar(accion, porDefecto) {
    setError(null);
    try {
      await accion();
      cargar();
      return true;
    } catch (err) {
      setError(mensajeError(err, porDefecto));
      return false;
    }
  }

  async function crear(evento) {
    evento.preventDefault();
    if (!nombreNuevo.trim()) return;
    if (await ejecutar(() => partidosApi.crear(nombreNuevo.trim()), "No se pudo crear el partido.")) {
      setNombreNuevo("");
    }
  }

  async function guardar(evento) {
    evento.preventDefault();
    if (await ejecutar(() => partidosApi.actualizar(edicion.id, edicion.nombre.trim()), "No se pudo renombrar el partido.")) {
      setEdicion(null);
    }
  }

  function eliminar(partido) {
    if (!window.confirm(`¿Eliminar el partido «${partido.nombre}»?`)) return;
    ejecutar(() => partidosApi.eliminar(partido.id), "No se pudo eliminar el partido.");
  }

  function subirLogo(partido, archivo) {
    if (!archivo) return;
    ejecutar(() => partidosApi.subirLogo(partido.id, archivo), "No se pudo subir el logo.");
  }

  return (
    <div>
      <h2 className="titulo-pagina">Partidos políticos</h2>
      <p className="texto-suave">
        Cada partido se registra una vez y luego se inscribe en las votaciones en las que participa.
        Un partido inscrito en alguna votación no se puede eliminar.
      </p>

      {error && <div className="mensaje-error" role="alert">{error}</div>}

      <form className="fila-formulario" onSubmit={crear}>
        <input
          aria-label="Nombre del nuevo partido"
          placeholder="Nombre del nuevo partido"
          value={nombreNuevo}
          onChange={(e) => setNombreNuevo(e.target.value)}
          maxLength={100}
        />
        <button type="submit" className="boton boton-primario">
          Registrar partido
        </button>
      </form>

      {!partidos && !error && <p className="cargando">Cargando partidos...</p>}
      {partidos && (
        <ul className="lista-simple lista-partidos">
          {partidos.map((p) => (
            <li key={p.id}>
              {edicion?.id === p.id ? (
                <form className="fila-formulario" onSubmit={guardar}>
                  <input
                    aria-label="Nuevo nombre"
                    value={edicion.nombre}
                    onChange={(e) => setEdicion((x) => ({ ...x, nombre: e.target.value }))}
                    maxLength={100}
                    required
                  />
                  <button type="submit" className="boton">Guardar</button>
                  <button type="button" className="boton-enlace" onClick={() => setEdicion(null)}>
                    Cancelar
                  </button>
                </form>
              ) : (
                <>
                  <span className="partido-nombre">
                    {p.logo_url && <img src={urlLogo(p.logo_url)} alt="" className="logo-partido" />}
                    {p.nombre}
                  </span>
                  <span className="acciones-fila">
                    <label className="boton-enlace subir-logo">
                      Logo
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.svg,.webp"
                        onChange={(e) => subirLogo(p, e.target.files[0])}
                      />
                    </label>
                    <button className="boton-enlace" onClick={() => setEdicion({ id: p.id, nombre: p.nombre })}>
                      Renombrar
                    </button>
                    <button className="boton-enlace" onClick={() => eliminar(p)}>
                      Eliminar
                    </button>
                  </span>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default PartidosPage;
