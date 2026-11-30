import { useEffect, useRef, useState } from "react";
import { tarjetonApi } from "../services/api";
import { nodos, INICIO, usaDatos } from "../guia/flujoGuia";

/**
 * Ventana flotante con la guía del votante (chatbot de flujo guiado).
 * El flujo, las preguntas y las respuestas viven en guia/flujoGuia.js;
 * este componente solo dibuja la conversación y consulta el tarjetón
 * público cuando una respuesta lo necesita.
 */
function GuiaVotante() {
  const [abierta, setAbierta] = useState(false);
  const [mensajes, setMensajes] = useState([]);
  const [botones, setBotones] = useState([]);
  const [pensando, setPensando] = useState(false);
  const finRef = useRef(null);
  const botonAbrirRef = useRef(null);

  useEffect(() => {
    finRef.current?.scrollIntoView({ block: "end" });
  }, [mensajes, botones]);

  // Escape cierra la guía; al cerrarla, el foco vuelve al botón que la abrió.
  const fueAbierta = useRef(false);
  useEffect(() => {
    if (!abierta) {
      if (fueAbierta.current) botonAbrirRef.current?.focus();
      return undefined;
    }
    fueAbierta.current = true;
    const alPresionar = (e) => {
      if (e.key === "Escape") setAbierta(false);
    };
    window.addEventListener("keydown", alPresionar);
    return () => window.removeEventListener("keydown", alPresionar);
  }, [abierta]);

  async function responder(destino, parametro) {
    const nodo = nodos[destino];
    let tarjeton = [];
    setBotones([]);

    if (usaDatos(nodo)) {
      setPensando(true);
      try {
        tarjeton = await tarjetonApi.obtener();
      } catch {
        setPensando(false);
        setMensajes((m) => [
          ...m,
          { de: "guia", lineas: ["No pude consultar las votaciones en este momento. Intenta de nuevo en un rato."] },
        ]);
        setBotones(nodos.menu.siguientes.map((id) => ({ etiqueta: nodos[id].pregunta, destino: id })));
        return;
      }
      setPensando(false);
    }

    const lineas = typeof nodo.respuesta === "function" ? nodo.respuesta(tarjeton, parametro) : nodo.respuesta;
    const dinamicos = nodo.opciones ? nodo.opciones(tarjeton) : [];
    const fijos = nodo.siguientes.map((id) => ({ etiqueta: nodos[id].pregunta, destino: id }));

    setMensajes((m) => [...m, { de: "guia", lineas }]);
    setBotones([...dinamicos, ...fijos]);
  }

  function abrir() {
    setAbierta(true);
    if (mensajes.length === 0) responder(INICIO);
  }

  function cerrar() {
    setAbierta(false);
  }

  function elegir(boton) {
    setMensajes((m) => [...m, { de: "votante", lineas: [boton.etiqueta] }]);
    responder(boton.destino, boton.parametro);
  }

  if (!abierta) {
    return (
      <button ref={botonAbrirRef} type="button" className="guia-lanzador" onClick={abrir}>
        <span aria-hidden="true">?</span> Guía del votante
      </button>
    );
  }

  return (
    <section className="guia-panel" role="dialog" aria-label="Guía del votante">
      <header className="guia-cabecera">
        <div>
          <div className="guia-eyebrow">Preguntas frecuentes</div>
          <h3>Guía del votante</h3>
        </div>
        <button type="button" className="guia-cerrar" onClick={cerrar} aria-label="Cerrar la guía">
          ×
        </button>
      </header>

      <div className="guia-conversacion" aria-live="polite">
        {mensajes.map((mensaje, i) => (
          <div key={i} className={`guia-mensaje guia-mensaje-${mensaje.de}`}>
            {mensaje.lineas.map((linea, j) => (
              <p key={j}>{linea}</p>
            ))}
          </div>
        ))}
        {pensando && <div className="guia-mensaje guia-mensaje-guia guia-pensando">Consultando…</div>}

        {botones.length > 0 && (
          <div className="guia-opciones">
            {botones.map((boton) => (
              <button
                key={`${boton.destino}-${boton.parametro ?? ""}-${boton.etiqueta}`}
                type="button"
                className="guia-opcion"
                onClick={() => elegir(boton)}
              >
                {boton.etiqueta}
              </button>
            ))}
          </div>
        )}
        <div ref={finRef} />
      </div>
    </section>
  );
}

export default GuiaVotante;
