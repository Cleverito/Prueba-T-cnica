import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useSesion } from "../context/SesionContext";
import { ErrorApi } from "../services/api";

/** Inicio de sesión de administradores y testigos (RF-01). El votante no inicia sesión. */
function IngresarPage() {
  const { usuario, ingresar } = useSesion();
  const navigate = useNavigate();
  const location = useLocation();
  const [nombreUsuario, setNombreUsuario] = useState("");
  const [contrasena, setContrasena] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState(null);

  if (usuario) {
    return <Navigate to="/panel" replace />;
  }

  async function manejarEnvio(evento) {
    evento.preventDefault();
    setError(null);
    if (!nombreUsuario.trim() || !contrasena) {
      setError("Escribe tu usuario y tu contraseña.");
      return;
    }
    setEnviando(true);
    try {
      await ingresar(nombreUsuario.trim(), contrasena);
      navigate(location.state?.desde || "/panel", { replace: true });
    } catch (err) {
      setError(err instanceof ErrorApi ? err.message : "No se pudo conectar con el servidor.");
      setContrasena("");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="pagina-estrecha">
      <h2 className="titulo-pagina">Ingreso de administradores y testigos</h2>
      <p className="texto-suave">
        Si vienes a votar no necesitas una cuenta: entra a{" "}
        <Link to="/">Votar</Link> y usa tu número de cédula.
      </p>

      <form onSubmit={manejarEnvio}>
        <div className="campo">
          <label htmlFor="usuario">Usuario</label>
          <input
            id="usuario"
            autoComplete="username"
            value={nombreUsuario}
            onChange={(e) => setNombreUsuario(e.target.value)}
            autoFocus
          />
        </div>
        <div className="campo">
          <label htmlFor="contrasena">Contraseña</label>
          <input
            id="contrasena"
            type="password"
            autoComplete="current-password"
            value={contrasena}
            onChange={(e) => setContrasena(e.target.value)}
          />
        </div>

        {error && <div className="mensaje-error" role="alert">{error}</div>}

        <button type="submit" className="boton boton-primario" disabled={enviando}>
          {enviando ? "Ingresando..." : "Ingresar"}
        </button>
      </form>
    </div>
  );
}

export default IngresarPage;
