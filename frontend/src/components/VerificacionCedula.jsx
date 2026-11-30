import { useState } from "react";
import { votantesApi, ErrorApi } from "../services/api";

/**
 * Segundo paso del flujo de votación: verificar la cédula en el padrón
 * de la votación elegida. La verificación solo consulta; no registra nada.
 *
 * Nota de diseño: este componente NUNCA almacena la cédula en un
 * estado global ni la pasa "hacia arriba" más de lo necesario. Una
 * vez verificada, se entrega al padre solo para el siguiente paso
 * inmediato (emitir el voto) — reflejando en el frontend la misma
 * idea de no persistir vínculos innecesarios entre identidad y voto.
 */
function VerificacionCedula({ votacionId, onVerificada }) {
  const [cedula, setCedula] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  async function manejarEnvio(evento) {
    evento.preventDefault();
    setError(null);

    const limpia = cedula.trim();
    if (!limpia) {
      setError("Ingresa tu número de cédula para continuar.");
      return;
    }

    setCargando(true);
    try {
      const respuesta = await votantesApi.verificar(votacionId, limpia);
      if (respuesta.puede_votar) {
        onVerificada(limpia);
      } else {
        setError(respuesta.mensaje);
      }
    } catch (err) {
      setError(err instanceof ErrorApi ? err.message : "No se pudo conectar con el servidor. Intenta de nuevo.");
    } finally {
      setCargando(false);
    }
  }

  return (
    <div>
      <p className="texto-suave">
        Ingresa tu número de cédula. Solo se usa para comprobar que estás en el
        padrón de esta votación y que aún no has votado.
      </p>

      <form onSubmit={manejarEnvio}>
        <div className="campo">
          <label htmlFor="cedula">Número de cédula</label>
          <input
            id="cedula"
            type="text"
            inputMode="numeric"
            autoComplete="off"
            value={cedula}
            onChange={(e) => setCedula(e.target.value)}
            placeholder="Ej. 1000000001"
            autoFocus
          />
        </div>

        {error && <div className="mensaje-error" role="alert">{error}</div>}

        <button type="submit" className="boton boton-primario" disabled={cargando}>
          {cargando ? "Verificando..." : "Continuar"}
        </button>
      </form>
    </div>
  );
}

export default VerificacionCedula;
