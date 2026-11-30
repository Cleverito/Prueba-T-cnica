import { useState } from "react";
import { votacionesApi } from "../../services/api";
import { aCampoFecha, fechaHora, ETIQUETA_ESTADO, mensajeError } from "../../utils/formato";

// RN-04: el estado solo avanza borrador -> abierta -> cerrada.
const SIGUIENTE = {
  borrador: { estado: "abierta", accion: "Abrir votación", aviso: "Al abrirla ya no podrás cambiar sus partidos ni sus candidatos. ¿Abrir la votación?" },
  abierta: { estado: "cerrada", accion: "Cerrar votación", aviso: "Al cerrarla ya no se recibirán votos y no se puede reabrir. ¿Cerrar la votación?" },
};

const AYUDA_ESTADO = {
  borrador: "En borrador se configuran los partidos, los candidatos y el padrón. Todavía no se puede votar.",
  abierta: "Se están recibiendo votos. Los partidos y candidatos ya no cambian; aún se pueden agregar cédulas al padrón.",
  cerrada: "La votación terminó. No recibe votos ni admite cambios.",
};

function DatosVotacion({ votacion, esAdmin, onCambio, onEliminada }) {
  const [editando, setEditando] = useState(false);
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState(null);
  const [ocupado, setOcupado] = useState(false);

  const siguiente = SIGUIENTE[votacion.estado];

  async function ejecutar(accion, porDefecto) {
    setError(null);
    setOcupado(true);
    try {
      await accion();
      return true;
    } catch (err) {
      setError(mensajeError(err, porDefecto));
      return false;
    } finally {
      setOcupado(false);
    }
  }

  async function avanzarEstado() {
    if (!window.confirm(siguiente.aviso)) return;
    if (await ejecutar(() => votacionesApi.cambiarEstado(votacion.id, siguiente.estado), "No se pudo cambiar el estado.")) {
      onCambio();
    }
  }

  async function eliminar() {
    if (!window.confirm(`¿Eliminar «${votacion.nombre}»? También se eliminan sus inscripciones, candidatos y padrón.`)) return;
    if (await ejecutar(() => votacionesApi.eliminar(votacion.id), "No se pudo eliminar la votación.")) {
      onEliminada();
    }
  }

  function empezarEdicion() {
    setDatos({
      nombre: votacion.nombre,
      fecha_inicio: aCampoFecha(votacion.fecha_inicio),
      fecha_cierre: aCampoFecha(votacion.fecha_cierre),
    });
    setEditando(true);
  }

  async function guardar(evento) {
    evento.preventDefault();
    const ok = await ejecutar(
      () => votacionesApi.actualizar(votacion.id, { ...datos, nombre: datos.nombre.trim() }),
      "No se pudo guardar la votación."
    );
    if (ok) {
      setEditando(false);
      onCambio();
    }
  }

  const cambiar = (campo) => (e) => setDatos((d) => ({ ...d, [campo]: e.target.value }));

  return (
    <section className="seccion">
      {!editando ? (
        <>
          <div className="encabezado-seccion">
            <div>
              <span className={`insignia insignia-${votacion.estado}`}>{ETIQUETA_ESTADO[votacion.estado]}</span>
              <h2 className="titulo-votacion">{votacion.nombre}</h2>
              <p className="nota-mono">
                {fechaHora(votacion.fecha_inicio)} — {fechaHora(votacion.fecha_cierre)}
              </p>
            </div>
            {esAdmin && (
              <div className="fila-botones">
                {votacion.estado === "borrador" && (
                  <button className="boton" onClick={empezarEdicion} disabled={ocupado}>
                    Editar
                  </button>
                )}
                {siguiente && (
                  <button className="boton boton-primario" onClick={avanzarEstado} disabled={ocupado}>
                    {siguiente.accion}
                  </button>
                )}
              </div>
            )}
          </div>
          <p className="texto-suave">{AYUDA_ESTADO[votacion.estado]}</p>
        </>
      ) : (
        <form className="formulario-recuadro" onSubmit={guardar}>
          <h3>Editar votación</h3>
          <div className="campo">
            <label htmlFor="ev-nombre">Nombre</label>
            <input id="ev-nombre" value={datos.nombre} onChange={cambiar("nombre")} maxLength={120} required />
          </div>
          <div className="fila-campos">
            <div className="campo">
              <label htmlFor="ev-inicio">Inicio</label>
              <input id="ev-inicio" type="datetime-local" value={datos.fecha_inicio} onChange={cambiar("fecha_inicio")} required />
            </div>
            <div className="campo">
              <label htmlFor="ev-cierre">Cierre</label>
              <input id="ev-cierre" type="datetime-local" value={datos.fecha_cierre} onChange={cambiar("fecha_cierre")} required />
            </div>
          </div>
          <div className="fila-botones">
            <button type="submit" className="boton boton-primario" disabled={ocupado}>
              Guardar
            </button>
            <button type="button" className="boton" onClick={() => setEditando(false)}>
              Cancelar
            </button>
            <button type="button" className="boton boton-peligro" onClick={eliminar} disabled={ocupado}>
              Eliminar votación
            </button>
          </div>
        </form>
      )}
      {error && <div className="mensaje-error" role="alert">{error}</div>}
    </section>
  );
}

export default DatosVotacion;
