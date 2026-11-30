import { fechaHora } from "../utils/formato";

/**
 * Primer paso del votante: elegir una de las votaciones abiertas.
 * Recibe el tarjetón ya cargado (GET /tarjeton), que solo incluye
 * votaciones abiertas con sus partidos y candidatos.
 */
function SelectorVotacion({ votaciones, onElegir }) {
  if (votaciones.length === 0) {
    return (
      <div className="aviso">
        En este momento no hay votaciones abiertas. Si esperabas votar hoy,
        pregunta al organizador cuándo abre la tuya.
      </div>
    );
  }

  return (
    <ul className="lista-tarjetas">
      {votaciones.map((v) => (
        <li key={v.votacion_id}>
          <button type="button" className="tarjeta-votacion" onClick={() => onElegir(v)}>
            <span className="tarjeta-votacion-nombre">{v.votacion}</span>
            <span className="tarjeta-votacion-detalle">
              {v.partidos.length} {v.partidos.length === 1 ? "partido" : "partidos"} · cierra el{" "}
              {fechaHora(v.fecha_cierre)}
            </span>
            <span className="tarjeta-votacion-accion" aria-hidden="true">Elegir →</span>
          </button>
        </li>
      ))}
    </ul>
  );
}

export default SelectorVotacion;
