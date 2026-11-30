import { useCallback, useEffect, useState } from "react";
import { usuariosApi } from "../services/api";
import { aCampoFecha, fechaHora, mensajeError } from "../utils/formato";

const VACIO = { nombre_usuario: "", contrasena: "", fecha_vencimiento: "" };

const vigente = (u) => !u.fecha_vencimiento || new Date(u.fecha_vencimiento) > new Date();

/**
 * Cuentas de testigo (RF-02), solo para el administrador.
 * - Credenciales temporales: todo testigo tiene fecha de vencimiento
 *   (chk_usuario_vencimiento lo exige en la base).
 * - Revocar no borra la cuenta: la vence en ese momento, para que la
 *   bitácora conserve quién hizo cada cosa (fk_bitacora_usuario es RESTRICT).
 */
function TestigosPage() {
  const [usuarios, setUsuarios] = useState(null);
  const [nuevo, setNuevo] = useState(VACIO);
  const [edicion, setEdicion] = useState(null); // { id, fecha_vencimiento }
  const [error, setError] = useState(null);
  const [aviso, setAviso] = useState(null);

  const cargar = useCallback(() => {
    usuariosApi
      .listar()
      .then(setUsuarios)
      .catch((err) => setError(mensajeError(err, "No se pudieron cargar las cuentas.")));
  }, []);

  useEffect(cargar, [cargar]);

  async function ejecutar(accion, porDefecto, mensajeOk) {
    setError(null);
    setAviso(null);
    try {
      await accion();
      setAviso(mensajeOk);
      cargar();
      return true;
    } catch (err) {
      setError(mensajeError(err, porDefecto));
      return false;
    }
  }

  async function crear(evento) {
    evento.preventDefault();
    const ok = await ejecutar(
      () => usuariosApi.crearTestigo({ ...nuevo, nombre_usuario: nuevo.nombre_usuario.trim() }),
      "No se pudo crear la cuenta.",
      `Cuenta de testigo «${nuevo.nombre_usuario.trim()}» creada.`
    );
    if (ok) setNuevo(VACIO);
  }

  async function guardarVencimiento(evento) {
    evento.preventDefault();
    const ok = await ejecutar(
      () => usuariosApi.cambiarVencimiento(edicion.id, edicion.fecha_vencimiento),
      "No se pudo cambiar el vencimiento.",
      "Vencimiento actualizado."
    );
    if (ok) setEdicion(null);
  }

  function revocar(u) {
    if (!window.confirm(`¿Revocar la cuenta de «${u.nombre_usuario}»? Dejará de poder ingresar de inmediato.`)) return;
    ejecutar(() => usuariosApi.revocar(u.id), "No se pudo revocar la cuenta.", `Cuenta de «${u.nombre_usuario}» revocada.`);
  }

  const cambiar = (campo) => (e) => setNuevo((n) => ({ ...n, [campo]: e.target.value }));

  return (
    <div>
      <h2 className="titulo-pagina">Testigos</h2>
      <p className="texto-suave">
        Los testigos supervisan sin modificar nada: consultan votaciones, participación, bitácora y, cuando una
        votación se cierra, sus resultados. Sus credenciales vencen en la fecha que indiques.
      </p>

      {aviso && <div className="mensaje-exito" role="status">{aviso}</div>}
      {error && <div className="mensaje-error" role="alert">{error}</div>}

      {!usuarios && !error && <p className="cargando">Cargando cuentas...</p>}
      {usuarios && (
        <div className="tabla-contenedor">
          <table className="tabla">
            <thead>
              <tr>
                <th>Usuario</th>
                <th>Rol</th>
                <th>Creada</th>
                <th>Vence</th>
                <th>Estado</th>
                <th aria-label="Acciones" />
              </tr>
            </thead>
            <tbody>
              {usuarios.map((u) => (
                <tr key={u.id}>
                  <td>{u.nombre_usuario}</td>
                  <td>{u.rol}</td>
                  <td className="celda-mono">{fechaHora(u.fecha_creacion)}</td>
                  <td className="celda-mono">
                    {edicion?.id === u.id ? (
                      <form className="fila-formulario" onSubmit={guardarVencimiento}>
                        <input
                          aria-label="Nueva fecha de vencimiento"
                          type="datetime-local"
                          value={edicion.fecha_vencimiento}
                          onChange={(e) => setEdicion((x) => ({ ...x, fecha_vencimiento: e.target.value }))}
                          required
                        />
                        <button type="submit" className="boton">Guardar</button>
                        <button type="button" className="boton-enlace" onClick={() => setEdicion(null)}>
                          Cancelar
                        </button>
                      </form>
                    ) : u.fecha_vencimiento ? (
                      fechaHora(u.fecha_vencimiento)
                    ) : (
                      "No vence"
                    )}
                  </td>
                  <td>
                    <span className={`insignia ${vigente(u) ? "insignia-abierta" : "insignia-cerrada"}`}>
                      {vigente(u) ? "Vigente" : "Vencida"}
                    </span>
                  </td>
                  <td>
                    {u.rol === "testigo" && edicion?.id !== u.id && (
                      <span className="acciones-fila">
                        <button
                          className="boton-enlace"
                          onClick={() => setEdicion({ id: u.id, fecha_vencimiento: aCampoFecha(u.fecha_vencimiento) })}
                        >
                          Vencimiento
                        </button>
                        {vigente(u) && (
                          <button className="boton-enlace" onClick={() => revocar(u)}>
                            Revocar
                          </button>
                        )}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <form className="formulario-recuadro" onSubmit={crear}>
        <h3>Nueva cuenta de testigo</h3>
        <div className="fila-campos">
          <div className="campo">
            <label htmlFor="t-usuario">Usuario</label>
            <input
              id="t-usuario"
              value={nuevo.nombre_usuario}
              onChange={cambiar("nombre_usuario")}
              pattern="[A-Za-z0-9._\-]{4,50}"
              title="De 4 a 50 caracteres: letras, dígitos, punto, guion o guion bajo"
              autoComplete="off"
              required
            />
          </div>
          <div className="campo">
            <label htmlFor="t-contrasena">Contraseña temporal</label>
            <input
              id="t-contrasena"
              type="password"
              value={nuevo.contrasena}
              onChange={cambiar("contrasena")}
              minLength={8}
              autoComplete="new-password"
              required
            />
          </div>
          <div className="campo">
            <label htmlFor="t-vence">Vence</label>
            <input id="t-vence" type="datetime-local" value={nuevo.fecha_vencimiento} onChange={cambiar("fecha_vencimiento")} required />
          </div>
        </div>
        <button type="submit" className="boton boton-primario">
          Crear testigo
        </button>
      </form>
    </div>
  );
}

export default TestigosPage;
