/**
 * Formato de fechas para mostrar. La API entrega fechas sin zona horaria
 * ("2026-12-01T16:00:00"); el navegador las interpreta como hora local,
 * que es como se registraron.
 */

export function fechaHora(valor) {
  if (!valor) return "—";
  return new Date(valor).toLocaleString("es-CO", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function fechaLarga(valor) {
  return new Date(valor).toLocaleDateString("es-CO", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

export function hora(valor) {
  return new Date(valor).toLocaleTimeString("es-CO", { hour: "numeric", minute: "2-digit" });
}

export const ETIQUETA_ESTADO = {
  borrador: "Borrador",
  abierta: "Abierta",
  cerrada: "Cerrada",
};

/** Valor para un <input type="datetime-local"> a partir de una fecha de la API. */
export function aCampoFecha(valor) {
  return valor ? valor.slice(0, 16) : "";
}

/** Mensaje legible de un error de la API o de red. */
export function mensajeError(err, porDefecto) {
  return err?.codigo ? err.message : porDefecto;
}
