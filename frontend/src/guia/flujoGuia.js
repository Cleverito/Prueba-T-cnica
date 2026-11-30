/**
 * Guía del votante: chatbot de flujo guiado (RF-19).
 *
 * No interpreta texto libre ni usa modelos de lenguaje: el votante elige
 * entre preguntas predefinidas con botones. Las respuestas son de dos tipos:
 * - Fijas: explicaciones del proceso, escritas aquí.
 * - Con datos reales: se calculan con el tarjetón público (GET /tarjeton,
 *   vista vw_oferta_electoral): votaciones abiertas, cierres y candidatos.
 *
 * La guía nunca pide ni consulta una cédula: así nadie puede usarla para
 * averiguar si otra persona votó.
 *
 * Cada nodo tiene:
 *   pregunta   texto del botón que lleva a él
 *   respuesta  arreglo de párrafos, o función (tarjeton, parametro) que lo devuelve
 *   siguientes ids de los botones que se ofrecen después
 *   opciones   (opcional) función (tarjeton) que devuelve botones dinámicos
 */
import { fechaLarga, hora } from "../utils/formato";

export const INICIO = "inicio";

const MENU = ["abiertas", "cierre", "candidatos", "como", "secreto", "no_puedo", "cambiar", "directo", "resultados"];

function listaCandidatos(votacion) {
  return votacion.partidos.map((p) => {
    if (p.candidatos.length === 0) {
      return `${p.partido}: sin candidatos; se puede votar directo por el partido.`;
    }
    const nombres = p.candidatos.map((c) => `${c.numero} · ${c.nombre}`).join(", ");
    return `${p.partido}: ${nombres}.`;
  });
}

export const nodos = {
  [INICIO]: {
    respuesta: [
      "Hola, soy la guía del votante. Respondo preguntas frecuentes sobre cómo votar en este sistema.",
      "Elige una pregunta:",
    ],
    siguientes: MENU,
  },

  menu: {
    pregunta: "Otra pregunta",
    respuesta: ["Claro. ¿Qué más quieres saber?"],
    siguientes: MENU,
  },

  // ── Respuestas con datos reales (tarjetón público) ──
  abiertas: {
    pregunta: "¿Qué votaciones están abiertas?",
    respuesta: (tarjeton) => {
      if (tarjeton.length === 0) return ["En este momento no hay votaciones abiertas."];
      return [
        tarjeton.length === 1
          ? "Ahora hay una votación abierta:"
          : `Ahora hay ${tarjeton.length} votaciones abiertas:`,
        ...tarjeton.map((v) => `${v.votacion} (cierra el ${fechaLarga(v.fecha_cierre)} a las ${hora(v.fecha_cierre)}).`),
        "Solo puedes votar en las que tengan tu cédula en su padrón.",
      ];
    },
    siguientes: ["candidatos", "como", "menu"],
  },

  cierre: {
    pregunta: "¿Hasta cuándo puedo votar?",
    respuesta: (tarjeton) => {
      if (tarjeton.length === 0) return ["Ahora no hay votaciones abiertas, así que no se está recibiendo ningún voto."];
      return [
        "Puedes votar mientras la votación esté abierta:",
        ...tarjeton.map((v) => `${v.votacion}: hasta el ${fechaLarga(v.fecha_cierre)} a las ${hora(v.fecha_cierre)}.`),
        "Cuando el administrador la cierra, ya no se aceptan votos.",
      ];
    },
    siguientes: ["abiertas", "no_puedo", "menu"],
  },

  candidatos: {
    pregunta: "¿Quiénes son los candidatos?",
    respuesta: (tarjeton) => {
      if (tarjeton.length === 0) return ["Ahora no hay votaciones abiertas, así que no hay candidatos para mostrar."];
      if (tarjeton.length === 1) return [`En «${tarjeton[0].votacion}»:`, ...listaCandidatos(tarjeton[0])];
      return ["Hay varias votaciones abiertas. ¿De cuál quieres ver los candidatos?"];
    },
    // Si hay varias votaciones, se ofrece un botón por cada una.
    opciones: (tarjeton) =>
      tarjeton.length > 1
        ? tarjeton.map((v) => ({ etiqueta: v.votacion, destino: "candidatos_de", parametro: v.votacion_id }))
        : [],
    siguientes: ["directo", "como", "menu"],
  },

  candidatos_de: {
    respuesta: (tarjeton, votacionId) => {
      const votacion = tarjeton.find((v) => v.votacion_id === votacionId);
      if (!votacion) return ["Esa votación ya no está abierta."];
      return [`En «${votacion.votacion}»:`, ...listaCandidatos(votacion)];
    },
    siguientes: ["candidatos", "como", "menu"],
  },

  // ── Respuestas fijas ──
  como: {
    pregunta: "¿Cómo voto?",
    respuesta: [
      "1. Elige la votación abierta en la que participas.",
      "2. Escribe tu número de cédula. El sistema solo comprueba que estés en el padrón de esa votación y que no hayas votado.",
      "3. Marca un candidato, o el voto directo por un partido.",
      "4. Revisa tu selección y pulsa «Sellar mi voto». Después no se puede cambiar.",
    ],
    siguientes: ["secreto", "no_puedo", "menu"],
  },

  secreto: {
    pregunta: "¿Mi voto es secreto?",
    respuesta: [
      "Sí. El sistema guarda dos cosas por separado: en el padrón, solo si tu cédula ya votó; en los votos, solo qué se votó y cuándo.",
      "No existe ningún dato que una tu cédula con tu voto, ni siquiera para el administrador o los testigos.",
    ],
    siguientes: ["cambiar", "como", "menu"],
  },

  no_puedo: {
    pregunta: "No me deja votar con mi cédula",
    respuesta: [
      "Puede pasar por una de estas razones:",
      "• Tu cédula no está en el padrón de esa votación (cada votación tiene el suyo).",
      "• Ya votaste en esa votación.",
      "• Tu cédula fue bloqueada por el administrador.",
      "• La votación todavía no abre o ya cerró.",
      "Si crees que es un error, comunícate con quien organiza la votación. Esta guía no consulta cédulas, para que nadie pueda averiguar si otra persona votó.",
    ],
    siguientes: ["cierre", "abiertas", "menu"],
  },

  cambiar: {
    pregunta: "¿Puedo cambiar mi voto?",
    respuesta: [
      "No. Un voto sellado es definitivo: el sistema no permite modificarlo ni borrarlo, ni siquiera al administrador.",
      "Por eso se pide una confirmación antes de sellarlo.",
    ],
    siguientes: ["secreto", "menu"],
  },

  directo: {
    pregunta: "¿Qué es el voto directo por partido?",
    respuesta: [
      "Es un voto por la lista del partido sin escoger a un candidato.",
      "Suma al total del partido y en los resultados aparece aparte, como votos directos al partido.",
    ],
    siguientes: ["candidatos", "menu"],
  },

  resultados: {
    pregunta: "¿Cuándo se conocen los resultados?",
    respuesta: [
      "Cuando la votación se cierra. A partir de ese momento el administrador y los testigos pueden consultar el conteo por partido y por candidato.",
      "Mientras está abierta nadie ve resultados parciales, ni siquiera el administrador: así nadie puede deducir por quién votó cada persona.",
    ],
    siguientes: ["cierre", "menu"],
  },
};

/** Un nodo necesita el tarjetón si su respuesta o sus opciones se calculan con datos. */
export function usaDatos(nodo) {
  return typeof nodo.respuesta === "function" || typeof nodo.opciones === "function";
}
