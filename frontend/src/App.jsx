import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { SesionProvider } from "./context/SesionContext";
import Cabecera from "./components/Cabecera";
import RutaProtegida from "./components/RutaProtegida";
import VotarPage from "./pages/VotarPage";
import IngresarPage from "./pages/IngresarPage";
import PanelPage from "./pages/PanelPage";
import PartidosPage from "./pages/PartidosPage";
import "./styles/global.css";

function App() {
  return (
    <BrowserRouter>
      <SesionProvider>
        <div className="app-shell">
          <Cabecera />
          <main className="contenido-principal">
            <Routes>
              {/* Público: el votante no tiene cuenta */}
              <Route path="/" element={<VotarPage />} />
              <Route path="/ingresar" element={<IngresarPage />} />

              {/* Administrador y testigo */}
              <Route
                path="/panel"
                element={
                  <RutaProtegida>
                    <PanelPage />
                  </RutaProtegida>
                }
              />

              {/* Solo administrador */}
              <Route
                path="/partidos"
                element={
                  <RutaProtegida roles={["administrador"]}>
                    <PartidosPage />
                  </RutaProtegida>
                }
              />

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
          <footer className="pie-pagina">Sistema Electoral · Proyecto académico</footer>
        </div>
      </SesionProvider>
    </BrowserRouter>
  );
}

export default App;
