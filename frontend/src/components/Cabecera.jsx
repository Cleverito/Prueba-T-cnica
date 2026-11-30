import { NavLink, useNavigate } from "react-router-dom";
import { useSesion } from "../context/SesionContext";

const claseEnlace = ({ isActive }) => (isActive ? "activo" : "");

function Cabecera() {
  const { usuario, esAdmin, salir } = useSesion();
  const navigate = useNavigate();

  function cerrarSesion() {
    salir();
    navigate("/");
  }

  return (
    <header className="cabecera">
      <div className="cabecera-contenido">
        <div>
          <div className="cabecera-eyebrow">República · Jornada Electoral</div>
          <h1 className="cabecera-titulo">Sistema Electoral</h1>
        </div>
        <nav className="navegacion" aria-label="Principal">
          <NavLink to="/" end className={claseEnlace}>
            Votar
          </NavLink>
          {usuario && (
            <>
              <NavLink to="/panel" className={claseEnlace}>
                Votaciones
              </NavLink>
              <NavLink to="/bitacora" className={claseEnlace}>
                Bitácora
              </NavLink>
            </>
          )}
          {esAdmin && (
            <>
              <NavLink to="/partidos" className={claseEnlace}>
                Partidos
              </NavLink>
              <NavLink to="/testigos" className={claseEnlace}>
                Testigos
              </NavLink>
            </>
          )}
          {usuario ? (
            <span className="sesion">
              <span className="sesion-usuario" title={`Sesión de ${usuario.rol}`}>
                {usuario.nombre_usuario} · {usuario.rol}
              </span>
              <button type="button" className="boton-enlace" onClick={cerrarSesion}>
                Salir
              </button>
            </span>
          ) : (
            <NavLink to="/ingresar" className={claseEnlace}>
              Ingresar
            </NavLink>
          )}
        </nav>
      </div>
    </header>
  );
}

export default Cabecera;
