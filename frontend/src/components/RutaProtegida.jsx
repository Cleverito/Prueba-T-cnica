import { Navigate, useLocation } from "react-router-dom";
import { useSesion } from "../context/SesionContext";

/**
 * Envuelve las páginas que requieren sesión. Sin sesión, lleva a
 * /ingresar y recuerda la página pedida para volver a ella. Con `roles`,
 * además exige uno de esos roles. El backend vuelve a validar todo:
 * esto solo evita mostrar pantallas que la API rechazaría.
 */
function RutaProtegida({ roles, children }) {
  const { usuario, verificando } = useSesion();
  const location = useLocation();

  if (verificando) {
    return <p className="cargando">Verificando la sesión...</p>;
  }
  if (!usuario) {
    return <Navigate to="/ingresar" state={{ desde: location.pathname }} replace />;
  }
  if (roles && !roles.includes(usuario.rol)) {
    return <div className="mensaje-error">Tu rol no permite ver esta página.</div>;
  }
  return children;
}

export default RutaProtegida;
