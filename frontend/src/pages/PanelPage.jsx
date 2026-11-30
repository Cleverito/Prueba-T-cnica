import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useSesion } from "../context/SesionContext";
import { votacionesApi } from "../services/api";
import { fechaHora, ETIQUETA_ESTADO, mensajeError } from "../utils/formato";

/** Formulario de nueva votación (solo administrador). Nace en borrador (RN-03). */
function NuevaVotacion({ onCreada }) {
  const [abierto, setAbierto] = useState(false);
  const [datos, setDatos] = useState({ nombre: "", fecha_inicio: "", fecha_cierre: "" });
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);

  const cambiar = (campo) => (e) => setDatos((d) => ({ ...d, [campo]: e.target.value }));

  async function crear(evento) {
    evento.preventDefault();
    setError(null);
    setEnviando(true);
    try {
      const votacion = await votacionesApi.crear({ ...datos, nombre: datos.nombre.trim() });
      onCreada(votacion);
    } catch (err) {
      setError(mensajeError(err, "No se pudo crear la votación."));
    } finally {
      setEnviando(false);
    }
  }

  if (!abierto) {
    return (
      <button className="boton boton-primario" onClick={() => setAbierto(true)}>
        Nueva votación
      </button>
    );
  }

  return (
    <form className="formulario-recuadro" onSubmit={crear}>
      <h3>Nueva votación</h3>
      <p className="texto-suave">
        Se crea en borrador. Mientras esté en borrador podrás inscribir partidos, candidatos y el padrón.
      </p>
      <div className="campo">
        <label htmlFor="nv-nombre">Nombre</label>
        <input id="nv-nombre" value={datos.nombre} onChange={cambiar("nombre")} maxLength={120} required />
      </div>
      <div className="fila-campos">
        <div className="campo">
          <label htmlFor="nv-inicio">Inicio</label>
          <input id="nv-inicio" type="datetime-local" value={datos.fecha_inicio} onChange={cambiar("fecha_inicio")} required />
        </div>
        <div className="campo">
          <label htmlFor="nv-cierre">Cierre</label>
          <input id="nv-cierre" type="datetime-local" value={datos.fecha_cierre} onChange={cambiar("fecha_cierre")} required />
        </div>
      </div>
      {error && <div className="mensaje-error" role="alert">{error}</div>}
      <div className="fila-botones">
        <button type="submit" className="boton boton-primario" disabled={enviando}>
          {enviando ? "Creando..." : "Crear votación"}
        </button>
        <button type="button" className="boton" onClick={() => setAbierto(false)}>
          Cancelar
        </button>
      </div>
    </form>
  );
}

/** Página de inicio del administrador y del testigo: las votaciones y su estado. */
function PanelPage() {
  const { usuario, esAdmin } = useSesion();
  const navigate = useNavigate();
  const [votaciones, setVotaciones] = useState(null);
  const [error, setError] = useState(null);

  const cargar = useCallback(() => {
    votacionesApi
      .listar()
      .then(setVotaciones)
      .catch((err) => setError(mensajeError(err, "No se pudieron cargar las votaciones.")));
  }, []);

  useEffect(cargar, [cargar]);

  return (
    <div>
      <p className="eyebrow">
        {esAdmin ? "Administrador" : "Testigo"} · {usuario.nombre_usuario}
      </p>
      <div className="encabezado-seccion">
        <h2>Votaciones</h2>
        {esAdmin && <NuevaVotacion onCreada={(v) => navigate(`/votaciones/${v.id}`)} />}
      </div>

      {error && <div className="mensaje-error">{error}</div>}
      {!votaciones && !error && <p className="cargando">Cargando votaciones...</p>}
      {votaciones?.length === 0 && <p className="texto-suave">Todavía no hay votaciones.</p>}

      {votaciones?.length > 0 && (
        <div className="tabla-contenedor">
          <table className="tabla">
            <thead>
              <tr>
                <th>Votación</th>
                <th>Estado</th>
                <th>Inicio</th>
                <th>Cierre</th>
              </tr>
            </thead>
            <tbody>
              {votaciones.map((v) => (
                <tr key={v.id}>
                  <td>
                    <Link to={`/votaciones/${v.id}`}>{v.nombre}</Link>
                  </td>
                  <td>
                    <span className={`insignia insignia-${v.estado}`}>{ETIQUETA_ESTADO[v.estado]}</span>
                  </td>
                  <td className="celda-mono">{fechaHora(v.fecha_inicio)}</td>
                  <td className="celda-mono">{fechaHora(v.fecha_cierre)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default PanelPage;
