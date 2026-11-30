import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authApi, almacenSesion, EVENTO_SESION_VENCIDA } from "../services/api";

/**
 * Sesión del administrador o testigo.
 *
 * Al cargar la aplicación, si hay un token guardado se valida contra
 * GET /auth/yo: el backend comprueba en cada solicitud que la cuenta siga
 * vigente, así que un testigo revocado pierde la sesión aunque su token
 * no haya vencido.
 */
const SesionContext = createContext(null);

export function SesionProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  const [verificando, setVerificando] = useState(() => Boolean(almacenSesion.leer()));

  useEffect(() => {
    if (!almacenSesion.leer()) return;
    authApi
      .yo()
      .then(setUsuario)
      .catch(() => almacenSesion.borrar())
      .finally(() => setVerificando(false));
  }, []);

  useEffect(() => {
    const alVencer = () => setUsuario(null);
    window.addEventListener(EVENTO_SESION_VENCIDA, alVencer);
    return () => window.removeEventListener(EVENTO_SESION_VENCIDA, alVencer);
  }, []);

  const ingresar = useCallback(async (nombreUsuario, contrasena) => {
    const respuesta = await authApi.iniciarSesion(nombreUsuario, contrasena);
    almacenSesion.guardar(respuesta.access_token);
    const cuenta = await authApi.yo();
    setUsuario(cuenta);
    return cuenta;
  }, []);

  const salir = useCallback(() => {
    almacenSesion.borrar();
    setUsuario(null);
  }, []);

  const valor = useMemo(
    () => ({
      usuario,
      verificando,
      esAdmin: usuario?.rol === "administrador",
      ingresar,
      salir,
    }),
    [usuario, verificando, ingresar, salir]
  );

  return <SesionContext.Provider value={valor}>{children}</SesionContext.Provider>;
}

export function useSesion() {
  return useContext(SesionContext);
}
