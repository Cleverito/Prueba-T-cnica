import { useState } from "react";
import { candidatosApi } from "../../services/api";
import { mensajeError } from "../../utils/formato";

const VACIO = { partido_id: "", numero: "", nombre: "" };

/**
 * Candidatos de la votación, agrupados por partido inscrito.
 * RN-08: solo se inscriben, editan o eliminan en borrador.
 * El número no se repite dentro del partido (uq_candidato_numero).
 */
function CandidatosVotacion({ votacionId, inscripciones, candidatos, editable, onCambio }) {
  const [nuevo, setNuevo] = useState(VACIO);
  const [edicion, setEdicion] = useState(null); // { id, partido_id, numero, nombre }
  const [error, setError] = useState(null);

  async function ejecutar(accion, porDefecto) {
    setError(null);
    try {
      await accion();
      onCambio();
      return true;
    } catch (err) {
      setError(mensajeError(err, porDefecto));
      return false;
    }
  }

  async function crear(evento) {
    evento.preventDefault();
    const ok = await ejecutar(
      () =>
        candidatosApi.crear({
          votacion_id: votacionId,
          partido_id: Number(nuevo.partido_id),
          numero: Number(nuevo.numero),
          nombre: nuevo.nombre.trim(),
        }),
      "No se pudo inscribir el candidato."
    );
    if (ok) setNuevo((n) => ({ ...VACIO, partido_id: n.partido_id }));
  }

  async function guardarEdicion(evento) {
    evento.preventDefault();
    const ok = await ejecutar(
      () =>
        candidatosApi.actualizar(edicion.id, {
          partido_id: Number(edicion.partido_id),
          numero: Number(edicion.numero),
          nombre: edicion.nombre.trim(),
        }),
      "No se pudo actualizar el candidato."
    );
    if (ok) setEdicion(null);
  }

  function eliminar(candidato) {
    if (!window.confirm(`¿Eliminar al candidato «${candidato.nombre}»?`)) return;
    ejecutar(() => candidatosApi.eliminar(candidato.id), "No se pudo eliminar el candidato.");
  }

  const cambiarNuevo = (campo) => (e) => setNuevo((n) => ({ ...n, [campo]: e.target.value }));
  const cambiarEdicion = (campo) => (e) => setEdicion((c) => ({ ...c, [campo]: e.target.value }));

  return (
    <section className="seccion">
      <h3>Candidatos</h3>
      {inscripciones.length === 0 && (
        <p className="texto-suave">Inscribe al menos un partido para poder agregar candidatos.</p>
      )}

      {inscripciones.map(({ partido }) => {
        const propios = candidatos.filter((c) => c.partido.id === partido.id);
        return (
          <div key={partido.id} className="grupo-partido">
            <h4>{partido.nombre}</h4>
            {propios.length === 0 ? (
              <p className="nota-mono">Sin candidatos: solo voto directo por el partido.</p>
            ) : (
              <ul className="lista-simple">
                {propios.map((c) =>
                  edicion?.id === c.id ? (
                    <li key={c.id}>
                      <form className="fila-formulario" onSubmit={guardarEdicion}>
                        <select aria-label="Partido" value={edicion.partido_id} onChange={cambiarEdicion("partido_id")}>
                          {inscripciones.map((i) => (
                            <option key={i.partido.id} value={i.partido.id}>
                              {i.partido.nombre}
                            </option>
                          ))}
                        </select>
                        <input aria-label="Número" type="number" min="1" className="campo-numero" value={edicion.numero} onChange={cambiarEdicion("numero")} required />
                        <input aria-label="Nombre" value={edicion.nombre} onChange={cambiarEdicion("nombre")} maxLength={120} required />
                        <button type="submit" className="boton">Guardar</button>
                        <button type="button" className="boton-enlace" onClick={() => setEdicion(null)}>
                          Cancelar
                        </button>
                      </form>
                    </li>
                  ) : (
                    <li key={c.id}>
                      <span>
                        <span className="numero-candidato">{c.numero}</span> {c.nombre}
                      </span>
                      {editable && (
                        <span className="acciones-fila">
                          <button
                            className="boton-enlace"
                            onClick={() => setEdicion({ id: c.id, partido_id: c.partido.id, numero: c.numero, nombre: c.nombre })}
                          >
                            Editar
                          </button>
                          <button className="boton-enlace" onClick={() => eliminar(c)}>
                            Eliminar
                          </button>
                        </span>
                      )}
                    </li>
                  )
                )}
              </ul>
            )}
          </div>
        );
      })}

      {editable && inscripciones.length > 0 && (
        <form className="fila-formulario" onSubmit={crear}>
          <select aria-label="Partido del candidato" value={nuevo.partido_id} onChange={cambiarNuevo("partido_id")} required>
            <option value="">Partido…</option>
            {inscripciones.map((i) => (
              <option key={i.partido.id} value={i.partido.id}>
                {i.partido.nombre}
              </option>
            ))}
          </select>
          <input aria-label="Número" type="number" min="1" placeholder="N.º" className="campo-numero" value={nuevo.numero} onChange={cambiarNuevo("numero")} required />
          <input aria-label="Nombre del candidato" placeholder="Nombre completo" value={nuevo.nombre} onChange={cambiarNuevo("nombre")} maxLength={120} required />
          <button type="submit" className="boton">Agregar candidato</button>
        </form>
      )}
      {error && <div className="mensaje-error" role="alert">{error}</div>}
    </section>
  );
}

export default CandidatosVotacion;
