import { useCallback, useEffect, useState } from "react";
import SelectorVotacion from "../components/SelectorVotacion";
import VerificacionCedula from "../components/VerificacionCedula";
import FormularioVoto from "../components/FormularioVoto";
import GuiaVotante from "../components/GuiaVotante";
import { tarjetonApi } from "../services/api";
import { hora } from "../utils/formato";

const PASOS = ["Votación", "Cédula", "Tarjetón"];

/**
 * Flujo del votante, sin cuenta: elegir la votación abierta, verificar
 * la cédula en su padrón y marcar el tarjetón. Al terminar, la pantalla
 * se puede reiniciar para el siguiente votante (por ejemplo, en un
 * punto de votación compartido) y no conserva la cédula anterior.
 */
function VotarPage() {
  const [tarjeton, setTarjeton] = useState(null);
  const [errorCarga, setErrorCarga] = useState(null);
  const [votacion, setVotacion] = useState(null);
  const [cedula, setCedula] = useState(null);
  const [votoConfirmado, setVotoConfirmado] = useState(null);

  const cargarTarjeton = useCallback(() => {
    setErrorCarga(null);
    tarjetonApi
      .obtener()
      .then(setTarjeton)
      .catch(() => setErrorCarga("No se pudo cargar la información de las votaciones."));
  }, []);

  useEffect(cargarTarjeton, [cargarTarjeton]);

  function reiniciar() {
    setVotacion(null);
    setCedula(null);
    setVotoConfirmado(null);
    setTarjeton(null);
    cargarTarjeton();
  }

  const pasoActual = !votacion ? 0 : !cedula ? 1 : 2;

  let contenido;
  if (votoConfirmado) {
    contenido = (
      <div>
        <h2 className="titulo-pagina">Voto registrado</h2>
        <div className="mensaje-exito" role="status">
          Tu voto en «{votacion.votacion}» quedó sellado correctamente. Gracias por participar.
        </div>
        <p className="nota-mono">Registrado a las {hora(votoConfirmado.fecha_hora)}</p>
        <button className="boton" onClick={reiniciar}>
          Terminar
        </button>
      </div>
    );
  } else if (errorCarga) {
    contenido = (
      <div>
        <div className="mensaje-error">{errorCarga}</div>
        <button className="boton" onClick={cargarTarjeton}>Reintentar</button>
      </div>
    );
  } else if (!tarjeton) {
    contenido = <p className="cargando">Cargando votaciones abiertas...</p>;
  } else if (!votacion) {
    contenido = (
      <div>
        <h2 className="titulo-pagina">¿En qué votación vas a participar?</h2>
        <SelectorVotacion votaciones={tarjeton} onElegir={setVotacion} />
      </div>
    );
  } else {
    contenido = (
      <div>
        <div className="votacion-elegida">
          <span>
            Votación: <strong>{votacion.votacion}</strong>
          </span>
          {!cedula && (
            <button className="boton-enlace" onClick={() => setVotacion(null)}>
              Cambiar
            </button>
          )}
        </div>
        {!cedula ? (
          <>
            <h2 className="titulo-pagina">Verificación de identidad</h2>
            <VerificacionCedula votacionId={votacion.votacion_id} onVerificada={setCedula} />
          </>
        ) : (
          <>
            <h2 className="titulo-pagina">Tarjetón electoral</h2>
            <FormularioVoto
              votacion={votacion}
              cedula={cedula}
              onVotoRegistrado={(voto) => {
                setVotoConfirmado(voto);
                setCedula(null); // la cédula no se conserva después de votar
              }}
            />
          </>
        )}
      </div>
    );
  }

  return (
    <div>
      {!votoConfirmado && (
        <ol className="pasos" aria-label="Pasos para votar">
          {PASOS.map((paso, i) => (
            <li
              key={paso}
              className={i === pasoActual ? "paso-actual" : i < pasoActual ? "paso-hecho" : ""}
              aria-current={i === pasoActual ? "step" : undefined}
            >
              <span className="paso-numero">{i + 1}</span> {paso}
            </li>
          ))}
        </ol>
      )}
      {contenido}
      <GuiaVotante />
    </div>
  );
}

export default VotarPage;
