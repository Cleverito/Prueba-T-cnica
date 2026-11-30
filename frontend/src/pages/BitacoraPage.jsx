import { useEffect, useState } from "react";
import { bitacoraApi, votacionesApi } from "../services/api";
import { fechaHora, mensajeError } from "../utils/formato";

const ETIQUETA_ACCION = {
  crear: "Crear",
  modificar: "Modificar",
  eliminar: "Eliminar",
  inscribir: "Inscribir",
  cambiar_estado: "Cambiar estado",
  revocar: "Revocar",
};

/**
 * Bitácora de auditoría (RF-17), para administrador y testigo.
 * Lee la vista vw_bitacora_detalle a través de GET /bitacora. Es de solo
 * lectura: la API no tiene endpoints para cambiarla y la base lo impide
 * con trg_bitacora_inmutable. No contiene votos ni números de cédula.
 */
function BitacoraPage() {
  const [votaciones, setVotaciones] = useState([]);
  const [filtros, setFiltros] = useState({ votacionId: "", usuario: "" });
  const [registros, setRegistros] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    votacionesApi.listar().then(setVotaciones).catch(() => setVotaciones([]));
  }, []);

  useEffect(() => {
    setRegistros(null);
    bitacoraApi
      .consultar({ votacionId: filtros.votacionId || undefined, usuario: filtros.usuario || undefined })
      .then((r) => {
        setRegistros(r);
        setError(null);
      })
      .catch((err) => setError(mensajeError(err, "No se pudo consultar la bitácora.")));
  }, [filtros]);

  const usuarios = registros ? [...new Set(registros.map((r) => r.usuario))].sort() : [];

  return (
    <div>
      <h2 className="titulo-pagina">Bitácora</h2>
      <p className="texto-suave">
        Cada acción administrativa queda registrada en la misma transacción que la produjo, y nadie
        puede modificar ni borrar estos registros. Los votos no se registran aquí.
      </p>

      <div className="filtros">
        <div className="campo">
          <label htmlFor="f-votacion">Votación</label>
          <select
            id="f-votacion"
            value={filtros.votacionId}
            onChange={(e) => setFiltros((f) => ({ ...f, votacionId: e.target.value }))}
          >
            <option value="">Todas</option>
            {votaciones.map((v) => (
              <option key={v.id} value={v.id}>
                {v.nombre}
              </option>
            ))}
          </select>
        </div>
        <div className="campo">
          <label htmlFor="f-usuario">Usuario</label>
          <select
            id="f-usuario"
            value={filtros.usuario}
            onChange={(e) => setFiltros((f) => ({ ...f, usuario: e.target.value }))}
          >
            <option value="">Todos</option>
            {(filtros.usuario && !usuarios.includes(filtros.usuario) ? [filtros.usuario, ...usuarios] : usuarios).map(
              (u) => (
                <option key={u} value={u}>
                  {u}
                </option>
              )
            )}
          </select>
        </div>
      </div>

      {error && <div className="mensaje-error">{error}</div>}
      {!registros && !error && <p className="cargando">Consultando la bitácora...</p>}
      {registros?.length === 0 && <p className="texto-suave">No hay registros con estos filtros.</p>}

      {registros?.length > 0 && (
        <div className="tabla-contenedor">
          <table className="tabla tabla-bitacora">
            <thead>
              <tr>
                <th scope="col">Fecha</th>
                <th scope="col">Usuario</th>
                <th scope="col">Acción</th>
                <th scope="col">Detalle</th>
              </tr>
            </thead>
            <tbody>
              {registros.map((r) => (
                <tr key={r.id}>
                  <td className="celda-mono">{fechaHora(r.fecha_hora)}</td>
                  <td>
                    {r.usuario}
                    <span className="nota-celda">{r.rol}</span>
                  </td>
                  <td>
                    <span className="insignia insignia-accion">{ETIQUETA_ACCION[r.accion] ?? r.accion}</span>
                    <span className="nota-celda">{r.entidad}</span>
                  </td>
                  <td>
                    {r.detalle}
                    {r.votacion && <span className="nota-celda">{r.votacion}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default BitacoraPage;
