import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useSesion } from "../context/SesionContext";
import { votacionesApi, candidatosApi } from "../services/api";
import { mensajeError } from "../utils/formato";
import DatosVotacion from "../components/votacion/DatosVotacion";
import PartidosInscritos from "../components/votacion/PartidosInscritos";
import CandidatosVotacion from "../components/votacion/CandidatosVotacion";
import PadronVotacion from "../components/votacion/PadronVotacion";
import ResultadosVotacion from "../components/votacion/ResultadosVotacion";

/**
 * Detalle de una votación. El administrador la configura; el testigo
 * ve lo mismo en solo lectura. Lo que se puede cambiar depende del
 * estado (RN-04, RN-08): en borrador, todo; abierta, solo el padrón y
 * cerrarla; cerrada, nada.
 */
function VotacionPage() {
  const { id } = useParams();
  const votacionId = Number(id);
  const { esAdmin } = useSesion();
  const navigate = useNavigate();

  const [votacion, setVotacion] = useState(null);
  const [inscripciones, setInscripciones] = useState([]);
  const [candidatos, setCandidatos] = useState([]);
  const [participacion, setParticipacion] = useState(null);
  const [error, setError] = useState(null);

  const cargar = useCallback(async () => {
    try {
      const [v, ins, cand, part] = await Promise.all([
        votacionesApi.obtener(votacionId),
        votacionesApi.partidos(votacionId),
        candidatosApi.listar(votacionId),
        votacionesApi.participacion(votacionId),
      ]);
      setVotacion(v);
      setInscripciones(ins);
      setCandidatos(cand);
      setParticipacion(part);
      setError(null);
    } catch (err) {
      setError(mensajeError(err, "No se pudo cargar la votación."));
    }
  }, [votacionId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  if (error && !votacion) {
    return (
      <div>
        <div className="mensaje-error">{error}</div>
        <Link to="/panel">Volver a las votaciones</Link>
      </div>
    );
  }
  if (!votacion) return <p className="cargando">Cargando votación...</p>;

  const editable = esAdmin && votacion.estado === "borrador";

  return (
    <div>
      <Link to="/panel" className="volver">
        ← Votaciones
      </Link>

      <DatosVotacion
        votacion={votacion}
        esAdmin={esAdmin}
        onCambio={cargar}
        onEliminada={() => navigate("/panel")}
      />

      {votacion.estado !== "borrador" && <ResultadosVotacion votacion={votacion} />}

      <PartidosInscritos
        votacionId={votacionId}
        inscripciones={inscripciones}
        editable={editable}
        onCambio={cargar}
      />

      <CandidatosVotacion
        votacionId={votacionId}
        inscripciones={inscripciones}
        candidatos={candidatos}
        editable={editable}
        onCambio={cargar}
      />

      <PadronVotacion
        votacion={votacion}
        participacion={participacion}
        puedeRegistrar={esAdmin && votacion.estado !== "cerrada"}
        onCambio={cargar}
      />
    </div>
  );
}

export default VotacionPage;
