from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Base de datos
    database_url: str

    # Entorno de ejecución
    environment: str = "development"

    # extra="ignore": el .env compartido trae variables de Docker y del frontend.
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


# Instancia única compartida en toda la aplicación
# Uso: from app.config import settings; settings.database_url
settings = Settings()
