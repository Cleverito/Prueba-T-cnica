import { useEffect, useState } from "react";
import { partidosApi, votacionesApi } from "../../services/api";
import { mensajeError } from "../../utils/formato";

/**
 * Partidos inscritos en la votación (tabla inscripcion, N:M votación–partido).
 * Solo en borrador se inscriben o retiran; al retirar uno, la base borra
 * en cascada sus candidatos en esta votación (fk_candidato_inscripcion).
 */
function PartidosInscritos({ votacionId, inscripciones, editable, onCambio }) {
  const [todos, setTodos] = useState([]);
  const [elegido, setElegido] = useState("");
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!editable) return;
    partidosApi.listar().then(setTodos).catch(() => setTodos([]));
  }, [editable]);

  const inscritos = new Set(inscripciones.map((i) => i.partido.id));
  const disponibles = todos.filter((p) => !inscritos.has(p.id));

  async function inscribir(evento) {
    evento.preventDefault();
    if (!elegido) return;
    setError(null);
    try {
      await votacionesApi.inscribirPartido(votacionId, Number(elegido));
      setElegido("");
      onCambio();
    } catch (err) {
      setError(mensajeError(err, "No se pudo inscribir el partido."));
    }
  }

  async function retirar(inscripcion) {
    const aviso = `¿Retirar a «${inscripcion.partido.nombre}» de esta votación? Sus candidatos en esta votación también se eliminan.`;
    if (!window.confirm(aviso)) return;
    setError(null);
    try {
      await votacionesApi.retirarPartido(votacionId, inscripcion.partido.id);
      onCambio();
    } catch (err) {
      setError(mensajeError(err, "No se pudo retirar el partido."));
    }
  }

  return (
    <section className="seccion">
      <h3>Partidos inscritos</h3>
      {inscripciones.length === 0 ? (
        <p className="texto-suave">Ningún partido inscrito todavía.</p>
      ) : (
        <ul className="lista-simple">
          {inscripciones.map((i) => (
            <li key={i.partido.id}>
              <span>{i.partido.nombre}</span>
              {editable && (
                <button className="boton-enlace" onClick={() => retirar(i)}>
                  Retirar
                </button>
              )}
            </li>
          ))}
        </ul>
      )}

      {editable && (
        <form className="fila-formulario" onSubmit={inscribir}>
          <label htmlFor="inscribir-partido" className="solo-lectores">
            Partido para inscribir
          </label>
          <select id="inscribir-partido" value={elegido} onChange={(e) => setElegido(e.target.value)}>
            <option value="">
              {disponibles.length ? "Elige un partido…" : "No hay más partidos registrados"}
            </option>
            {disponibles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.nombre}
              </option>
            ))}
          </select>
          <button type="submit" className="boton" disabled={!elegido}>
            Inscribir
          </button>
        </form>
      )}
      {error && <div className="mensaje-error" role="alert">{error}</div>}
    </section>
  );
}

export default PartidosInscritos;
