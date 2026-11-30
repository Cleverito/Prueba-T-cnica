import { useCallback, useEffect, useState } from "react";
import { resultadosApi } from "../../services/api";
import { mensajeError } from "../../utils/formato";

/**
 * Resultados de la votación (vistas vw_resultados_partido y
 * vw_resultados_candidato). El administrador los ve en cualquier estado
 * (con la votación abierta son parciales); el testigo, solo cuando la
 * votación está cerrada (RF-14): la API responde 403 y aquí se explica.
 *
 * Gráfico: una barra horizontal por partido, en una sola serie y un solo
 * color, con el valor al final de la barra. La tabla misma es la vista
 * accesible de los datos.
 */
function ResultadosVotacion({ votacion }) {
  const [resultados, setResultados] = useState(null);
  const [bloqueado, setBloqueado] = useState(null);
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(true);

  const cargar = useCallback(() => {
    setCargando(true);
    resultadosApi
      .obtener(votacion.id)
      .then((r) => {
        setResultados(r);
        setBloqueado(null);
        setError(null);
      })
      .catch((err) => {
        if (err.codigo === "ACCESO_DENEGADO") setBloqueado(err.message);
        else setError(mensajeError(err, "No se pudieron cargar los resultados."));
      })
      .finally(() => setCargando(false));
  }, [votacion.id]);

  useEffect(cargar, [cargar, votacion.estado]);

  const parciales = votacion.estado === "abierta";

  return (
    <section className="seccion">
      <div className="encabezado-seccion">
        <div>
          <h3>{parciales ? "Resultados parciales" : "Resultados"}</h3>
          {parciales && !bloqueado && (
            <p className="nota-mono">La votación sigue abierta: estos números todavía pueden cambiar.</p>
          )}
        </div>
        {parciales && !bloqueado && (
          <button className="boton" onClick={cargar} disabled={cargando}>
            {cargando ? "Actualizando..." : "Actualizar"}
          </button>
        )}
      </div>

      {bloqueado && <div className="aviso">{bloqueado}</div>}
      {error && <div className="mensaje-error">{error}</div>}
      {!resultados && cargando && !bloqueado && <p className="cargando">Contando votos...</p>}

      {resultados && <TablaResultados resultados={resultados} />}
    </section>
  );
}

function TablaResultados({ resultados }) {
  const { total_votos: total, por_partido } = resultados;
  const partidos = [...por_partido].sort((a, b) => b.votos_totales - a.votos_totales);
  const maximo = Math.max(1, ...partidos.map((p) => p.votos_totales));
  const porcentaje = (n) => (total ? `${((100 * n) / total).toFixed(1)} %` : "—");

  return (
    <>
      <p className="total-votos">
        <span className="total-votos-cifra">{total}</span> {total === 1 ? "voto emitido" : "votos emitidos"}
      </p>

      <div className="tabla-contenedor">
        <table className="tabla tabla-resultados">
          <caption className="solo-lectores">Votos por partido y por candidato</caption>
          <thead>
            <tr>
              <th scope="col">Partido / candidato</th>
              <th scope="col" className="col-barra">Votos</th>
              <th scope="col" className="num">%</th>
            </tr>
          </thead>
          {partidos.map((p) => (
            <tbody key={p.partido_id}>
              <tr className="fila-partido">
                <th scope="row">{p.partido_nombre}</th>
                <td className="col-barra">
                  <span className="barra-pista" title={`${p.partido_nombre}: ${p.votos_totales} votos`}>
                    <span
                      className="barra-valor"
                      style={{ width: `${(100 * p.votos_totales) / maximo}%` }}
                    />
                  </span>
                  <span className="barra-etiqueta">{p.votos_totales}</span>
                </td>
                <td className="num">{porcentaje(p.votos_totales)}</td>
              </tr>
              {p.candidatos.map((c) => (
                <tr key={c.candidato_id} className="fila-candidato">
                  <td>
                    <span className="numero-candidato">{c.numero}</span> {c.candidato_nombre}
                  </td>
                  <td className="col-barra num-izq">{c.votos}</td>
                  <td className="num">{porcentaje(c.votos)}</td>
                </tr>
              ))}
              <tr className="fila-candidato">
                <td className="texto-directo">Votos directos al partido</td>
                <td className="col-barra num-izq">{p.votos_directos_partido}</td>
                <td className="num">{porcentaje(p.votos_directos_partido)}</td>
              </tr>
            </tbody>
          ))}
        </table>
      </div>
    </>
  );
}

export default ResultadosVotacion;
