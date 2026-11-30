import { useState } from "react";
import { votosApi, urlLogo, ErrorApi } from "../services/api";

/** El logo aparece solo cuando termina de cargar; si no carga, queda solo el nombre. */
function LogoPartido({ url }) {
  const [cargado, setCargado] = useState(false);
  if (!url) return null;
  return (
    <img
      src={urlLogo(url)}
      alt=""
      className="logo-partido"
      hidden={!cargado}
      onLoad={() => setCargado(true)}
    />
  );
}

/**
 * Tercer paso del flujo de votación: el tarjetón de la votación elegida.
 * Los partidos y candidatos llegan del tarjetón público (GET /tarjeton).
 *
 * Decisión de diseño relevante: la selección es de tipo radio (única),
 * nunca checkboxes. Esto hace que el "voto nulo por doble marcación"
 * sea estructuralmente imposible en esta interfaz — no se modela como
 * estado en la base de datos porque el frontend ya lo previene.
 */
function FormularioVoto({ votacion, cedula, onVotoRegistrado }) {
  const [seleccion, setSeleccion] = useState(null);
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);
  const [confirmando, setConfirmando] = useState(false);

  async function confirmarVoto() {
    if (!seleccion) return;
    setEnviando(true);
    setError(null);

    try {
      const voto = await votosApi.registrar(votacion.votacion_id, cedula, {
        candidatoId: seleccion.tipo === "candidato" ? seleccion.id : null,
        partidoId: seleccion.tipo === "partido" ? seleccion.id : null,
      });
      onVotoRegistrado(voto);
    } catch (err) {
      setConfirmando(false);
      setError(err instanceof ErrorApi ? err.message : "No se pudo registrar el voto. Intenta de nuevo.");
    } finally {
      setEnviando(false);
    }
  }

  const elegido = (tipo, id) => seleccion?.tipo === tipo && seleccion.id === id;

  return (
    <div>
      <p className="texto-suave">
        Selecciona un candidato, o vota directamente por un partido. Tu voto
        es anónimo: el sistema no guarda ninguna relación entre tu cédula y
        tu selección.
      </p>

      {error && <div className="mensaje-error" role="alert">{error}</div>}

      {votacion.partidos.map((partido) => (
        <fieldset key={partido.partido_id} className="partido-tarjeton" disabled={confirmando}>
          <legend>
            <LogoPartido url={partido.logo_url} />
            {partido.partido}
          </legend>

          {partido.candidatos.map((candidato) => (
            <label key={candidato.candidato_id} className="opcion-voto">
              <input
                type="radio"
                name="seleccion-voto"
                checked={elegido("candidato", candidato.candidato_id)}
                onChange={() =>
                  setSeleccion({
                    tipo: "candidato",
                    id: candidato.candidato_id,
                    etiqueta: `${candidato.numero} · ${candidato.nombre} (${partido.partido})`,
                  })
                }
              />
              <span className="numero-candidato">{candidato.numero}</span>
              <span>{candidato.nombre}</span>
            </label>
          ))}

          <label className="opcion-voto opcion-voto-partido">
            <input
              type="radio"
              name="seleccion-voto"
              checked={elegido("partido", partido.partido_id)}
              onChange={() =>
                setSeleccion({
                  tipo: "partido",
                  id: partido.partido_id,
                  etiqueta: `Voto directo a ${partido.partido}`,
                })
              }
            />
            <span>Voto directo por el partido (sin candidato)</span>
          </label>
        </fieldset>
      ))}

      {!confirmando ? (
        <button className="boton boton-primario" disabled={!seleccion} onClick={() => setConfirmando(true)}>
          Continuar con mi selección
        </button>
      ) : (
        <div className="confirmacion-voto">
          <p>
            Confirmas tu voto por: <strong>{seleccion.etiqueta}</strong>
          </p>
          <p className="nota-mono">Esta acción no se puede deshacer.</p>
          <div className="fila-botones">
            <button className="boton boton-primario" onClick={confirmarVoto} disabled={enviando}>
              {enviando ? "Registrando..." : "Sellar mi voto"}
            </button>
            <button className="boton" onClick={() => setConfirmando(false)} disabled={enviando}>
              Volver a elegir
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default FormularioVoto;
