import { useState } from "react";
import { votacionesApi } from "../../services/api";
import { mensajeError } from "../../utils/formato";

/** Separa lo pegado en cédulas: una por línea, o separadas por comas, espacios o punto y coma. */
function separarCedulas(texto) {
  return texto.split(/[\s,;]+/).map((c) => c.trim()).filter(Boolean);
}

/**
 * Padrón y participación.
 *
 * El padrón nunca se lista: solo se agregan cédulas y se ven conteos
 * (vista vw_participacion). Las cédulas pegadas se registran en una sola
 * transacción (POST /votaciones/{id}/votantes/lote) y la respuesta dice
 * cuáles ya estaban y cuáles tenían un formato inválido.
 */
function PadronVotacion({ votacion, participacion, puedeRegistrar, onCambio }) {
  const [texto, setTexto] = useState("");
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);

  const cantidad = separarCedulas(texto).length;

  async function registrar(evento) {
    evento.preventDefault();
    const cedulas = separarCedulas(texto);
    if (cedulas.length === 0) return;
    setError(null);
    setResultado(null);
    setEnviando(true);
    try {
      const r = await votacionesApi.registrarVotantesLote(votacion.id, cedulas);
      setResultado(r);
      setTexto("");
      onCambio();
    } catch (err) {
      setError(mensajeError(err, "No se pudo registrar el padrón."));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="seccion">
      <h3>Padrón y participación</h3>
      <p className="texto-suave">
        Solo pueden votar las cédulas registradas en el padrón de esta votación. Por el secreto del voto,
        el padrón no se puede listar: aquí solo se ven conteos.
      </p>

      {participacion && (
        <dl className="cifras">
          <div>
            <dt>Habilitados</dt>
            <dd>{participacion.habilitados}</dd>
          </div>
          <div>
            <dt>Votaron</dt>
            <dd>{participacion.votaron}</dd>
          </div>
          <div>
            <dt>Votos emitidos</dt>
            <dd>{participacion.votos_emitidos}</dd>
          </div>
          <div>
            <dt>Participación</dt>
            <dd>{participacion.porcentaje === null ? "—" : `${participacion.porcentaje} %`}</dd>
          </div>
        </dl>
      )}

      {puedeRegistrar && (
        <form onSubmit={registrar}>
          <div className="campo">
            <label htmlFor="padron">Cédulas habilitadas (una por línea)</label>
            <textarea
              id="padron"
              rows={6}
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              placeholder={"1000000001\n1000000002\n1000000003"}
              spellCheck={false}
            />
          </div>
          <button type="submit" className="boton boton-primario" disabled={cantidad === 0 || enviando}>
            {enviando
              ? "Registrando..."
              : cantidad === 0
                ? "Registrar cédulas"
                : `Registrar ${cantidad} ${cantidad === 1 ? "cédula" : "cédulas"}`}
          </button>
        </form>
      )}

      {resultado && (
        <div className="mensaje-exito" role="status">
          <p>
            {resultado.registradas} {resultado.registradas === 1 ? "cédula registrada" : "cédulas registradas"}.
          </p>
          {resultado.ya_registradas.length > 0 && (
            <p>Ya estaban en el padrón: {resultado.ya_registradas.join(", ")}.</p>
          )}
          {resultado.invalidas.length > 0 && (
            <p>
              Con formato inválido (deben ser de 6 a 10 dígitos), no se registraron:{" "}
              {resultado.invalidas.join(", ")}.
            </p>
          )}
        </div>
      )}
      {error && <div className="mensaje-error" role="alert">{error}</div>}
    </section>
  );
}

export default PadronVotacion;
