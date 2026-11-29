from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# Importar el paquete de modelos registra las 8 tablas en SQLAlchemy.
# Las tablas NO se crean desde aquí: la estructura vive en database/*.sql
# (fuente de verdad), que Docker carga al crear la base.
from app import models  # noqa: F401

# Importar routers
from app.routers import (
    auth_router,
    usuario_router,
    bitacora_router,
    tarjeton_router,
    votacion_router,
    partido_router,
    candidato_router,
    voto_router,
    votante_router,
    resultados_router,
)

# Importar manejadores de excepciones centralizados
from app.exceptions.exception_handlers import registrar_handlers


# ─────────────────────────────────────────
# Instancia principal de la aplicación
# ─────────────────────────────────────────
app = FastAPI(
    title="Sistema Electoral",
    description="API REST para registro y consulta de información electoral.",
    version="2.0.0",
    # Swagger UI disponible en /docs, ReDoc en /redoc
)


# ─────────────────────────────────────────
# Middleware: CORS
# Permite que React (corriendo en otro puerto) consuma la API
# ─────────────────────────────────────────
origins = [
    "http://localhost:3000",    # React en desarrollo local
    "http://localhost:5173",    # Vite (alternativa a CRA)
]

if settings.environment == "production":
    # En producción (Railway), agregar la URL pública del frontend
    # Esto se configura vía variable de entorno FRONTEND_URL en Railway
    import os
    frontend_url = os.getenv("FRONTEND_URL", "")
    if frontend_url:
        origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────
# Archivos estáticos (logos de partidos)
# ─────────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")


# ─────────────────────────────────────────
# Manejadores de excepciones centralizados
# ─────────────────────────────────────────
registrar_handlers(app)


# ─────────────────────────────────────────
# Routers
# ─────────────────────────────────────────
app.include_router(auth_router.router, prefix="/auth", tags=["Autenticación"])
app.include_router(usuario_router.router, prefix="/usuarios", tags=["Usuarios"])
app.include_router(tarjeton_router.router, prefix="/tarjeton", tags=["Público"])
app.include_router(votacion_router.router, prefix="/votaciones", tags=["Votaciones"])
app.include_router(partido_router.router, prefix="/partidos", tags=["Partidos"])
app.include_router(candidato_router.router, prefix="/candidatos", tags=["Candidatos"])
app.include_router(voto_router.router, prefix="/votos", tags=["Votos"])
app.include_router(votante_router.router, prefix="/votantes", tags=["Votantes"])
app.include_router(resultados_router.router, prefix="/resultados", tags=["Resultados"])
app.include_router(bitacora_router.router, prefix="/bitacora", tags=["Bitácora"])


# ─────────────────────────────────────────
# Health check (útil para Railway y Docker)
# ─────────────────────────────────────────
@app.get("/health", tags=["Sistema"])
def health_check():
    return {"status": "ok", "environment": settings.environment}
