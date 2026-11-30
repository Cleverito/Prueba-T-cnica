import { useEffect, useState } from "react";
import { useSesion } from "../context/SesionContext";
import { votacionesApi, ErrorApi } from "../services/api";
import { fechaHora, ETIQUETA_ESTADO } from "../utils/formato";

/** Página de inicio del administrador y del testigo: resumen de las votaciones. */
function PanelPage() {
  const { usuario } = useSesion();
  const [votaciones, setVotaciones] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    votacionesApi
      .listar()
      .then(setVotaciones)
      .catch((err) =>
        setError(err instanceof ErrorApi ? err.message : "No se pudieron cargar las votaciones.")
      );
  }, []);

  return (
    <div>
      <p className="eyebrow">
        {usuario.rol === "administrador" ? "Administrador" : "Testigo"} · {usuario.nombre_usuario}
      </p>
      <h2 className="titulo-pagina">Votaciones</h2>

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
                  <td>{v.nombre}</td>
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
