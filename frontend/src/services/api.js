/**
 * Servicio centralizado de comunicación con la API.
 *
 * Toda llamada HTTP del frontend pasa por aquí — ningún componente
 * hace fetch() directamente. Esto refleja en el frontend el mismo
 * principio aplicado al backend con los Repositories: una sola capa
 * que sabe "cómo" comunicarse, separada de los componentes que solo
 * necesitan saber "qué" pedir.
 *
 * Sesión: el token JWT del administrador o testigo se guarda en
 * sessionStorage. Sobrevive a recargar la página y se borra al cerrar
 * la pestaña. El votante no tiene cuenta, así que sus llamadas
 * (tarjetón, verificar cédula, votar) no llevan token.
 */

export const API_URL = process.env.REACT_APP_API_URL || "http://localhost:8000";

const CLAVE_TOKEN = "sistema-electoral.token";

/** Evento que se emite cuando la API rechaza el token (venció o fue revocado). */
export const EVENTO_SESION_VENCIDA = "sistema-electoral:sesion-vencida";

// sessionStorage puede no estar disponible (modo privado, políticas del
// navegador): en ese caso la sesión simplemente no se recuerda.
export const almacenSesion = {
  leer() {
    try {
      return sessionStorage.getItem(CLAVE_TOKEN);
    } catch {
      return null;
    }
  },
  guardar(token) {
    try {
      sessionStorage.setItem(CLAVE_TOKEN, token);
    } catch {
      /* sin almacenamiento: la sesión dura lo que dure la página */
    }
  },
  borrar() {
    try {
      sessionStorage.removeItem(CLAVE_TOKEN);
    } catch {
      /* nada que borrar */
    }
  },
};

class ErrorApi extends Error {
  constructor(codigo, mensaje, detalles, status) {
    super(mensaje);
    this.codigo = codigo;
    this.detalles = detalles;
    this.status = status;
  }
}

function mensajeDeValidacion(data) {
  // Errores 422 de Pydantic: { detail: [{ msg, loc, ... }] }
  const msg = data?.detail?.[0]?.msg;
  if (!msg) return "Ocurrió un error inesperado";
  return msg.replace(/^Value error, /, "");
}

async function manejarRespuesta(response, conToken) {
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && conToken) {
      // El token ya no sirve: se olvida y la aplicación vuelve a pedir sesión.
      almacenSesion.borrar();
      window.dispatchEvent(new Event(EVENTO_SESION_VENCIDA));
    }
    // Formato de error del backend: { error: { codigo, mensaje, detalles } }
    if (data?.error) {
      throw new ErrorApi(data.error.codigo, data.error.mensaje, data.error.detalles, response.status);
    }
    throw new ErrorApi("VALIDACION", mensajeDeValidacion(data), data, response.status);
  }

  return data;
}

async function solicitar(metodo, ruta, body) {
  const token = almacenSesion.leer();
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${ruta}`, {
    method: metodo,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return manejarRespuesta(response, Boolean(token));
}

function conConsulta(ruta, parametros) {
  const consulta = new URLSearchParams(
    Object.entries(parametros).filter(([, valor]) => valor !== undefined && valor !== null && valor !== "")
  ).toString();
  return consulta ? `${ruta}?${consulta}` : ruta;
}

/** Convierte una ruta de logo de la API (/static/...) en una URL completa. */
export function urlLogo(logoUrl) {
  if (!logoUrl) return null;
  return logoUrl.startsWith("/") ? `${API_URL}${logoUrl}` : logoUrl;
}

// ── Sesión ──
export const authApi = {
  /** OAuth2 password flow: usuario y contraseña van como formulario, no como JSON. */
  async iniciarSesion(usuario, contrasena) {
    const response = await fetch(`${API_URL}/auth/token`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({ username: usuario, password: contrasena }),
    });
    return manejarRespuesta(response, false);
  },
  yo: () => solicitar("GET", "/auth/yo"),
};

// ── Público (votante) ──
export const tarjetonApi = {
  obtener: (votacionId) => solicitar("GET", conConsulta("/tarjeton", { votacion_id: votacionId })),
};

export const votantesApi = {
  verificar: (votacionId, cedula) =>
    solicitar("POST", "/votantes/verificar", { votacion_id: votacionId, cedula }),
};

export const votosApi = {
  registrar: (votacionId, cedula, { candidatoId, partidoId }) => {
    const body = candidatoId
      ? { votacion_id: votacionId, candidato_id: candidatoId }
      : { votacion_id: votacionId, partido_id: partidoId };
    return solicitar("POST", conConsulta("/votos", { cedula }), body);
  },
};

// ── Votaciones ──
export const votacionesApi = {
  listar: () => solicitar("GET", "/votaciones"),
  obtener: (id) => solicitar("GET", `/votaciones/${id}`),
  crear: (datos) => solicitar("POST", "/votaciones", datos),
  actualizar: (id, datos) => solicitar("PUT", `/votaciones/${id}`, datos),
  eliminar: (id) => solicitar("DELETE", `/votaciones/${id}`),
  cambiarEstado: (id, estado) => solicitar("PATCH", `/votaciones/${id}/estado`, { estado }),
  partidos: (id) => solicitar("GET", `/votaciones/${id}/partidos`),
  inscribirPartido: (id, partidoId) =>
    solicitar("POST", `/votaciones/${id}/partidos`, { partido_id: partidoId }),
  retirarPartido: (id, partidoId) => solicitar("DELETE", `/votaciones/${id}/partidos/${partidoId}`),
  registrarVotante: (id, cedula) => solicitar("POST", `/votaciones/${id}/votantes`, { cedula }),
  registrarVotantesLote: (id, cedulas) => solicitar("POST", `/votaciones/${id}/votantes/lote`, { cedulas }),
  participacion: (id) => solicitar("GET", `/votaciones/${id}/participacion`),
};

// ── Partidos ──
export const partidosApi = {
  listar: () => solicitar("GET", "/partidos"),
  obtener: (id) => solicitar("GET", `/partidos/${id}`),
  crear: (nombre) => solicitar("POST", "/partidos", { nombre }),
  actualizar: (id, nombre) => solicitar("PUT", `/partidos/${id}`, { nombre }),
  eliminar: (id) => solicitar("DELETE", `/partidos/${id}`),
  async subirLogo(id, archivo) {
    // multipart/form-data: el navegador fija el Content-Type con su separador.
    const datos = new FormData();
    datos.append("archivo", archivo);
    const token = almacenSesion.leer();
    const response = await fetch(`${API_URL}/partidos/${id}/logo`, {
      method: "PATCH",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: datos,
    });
    return manejarRespuesta(response, Boolean(token));
  },
};

// ── Candidatos ──
export const candidatosApi = {
  listar: (votacionId) => solicitar("GET", conConsulta("/candidatos", { votacion_id: votacionId })),
  crear: (datos) => solicitar("POST", "/candidatos", datos),
  actualizar: (id, datos) => solicitar("PUT", `/candidatos/${id}`, datos),
  eliminar: (id) => solicitar("DELETE", `/candidatos/${id}`),
};

// ── Resultados, usuarios y bitácora ──
export const resultadosApi = {
  obtener: (votacionId) => solicitar("GET", conConsulta("/resultados", { votacion_id: votacionId })),
};

export const usuariosApi = {
  listar: () => solicitar("GET", "/usuarios"),
  crearTestigo: (datos) => solicitar("POST", "/usuarios/testigos", datos),
  obtener: (id) => solicitar("GET", `/usuarios/${id}`),
  cambiarVencimiento: (id, fechaVencimiento) =>
    solicitar("PUT", `/usuarios/${id}`, { fecha_vencimiento: fechaVencimiento }),
  // Eliminación lógica: la cuenta vence en ese momento (ver usuario_router.py).
  revocar: (id) => solicitar("DELETE", `/usuarios/${id}`),
};

export const bitacoraApi = {
  consultar: (filtros = {}) =>
    solicitar("GET", conConsulta("/bitacora", { votacion_id: filtros.votacionId, usuario: filtros.usuario })),
};

export { ErrorApi };
