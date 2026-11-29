from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Base de datos
    database_url: str

    # Tokens JWT (RNF-03). La clave de firma no tiene valor por defecto:
    # la aplicación no arranca sin ella (RNF-05: vive en el .env, no en el código).
    jwt_secret_key: str
    jwt_algoritmo: str = "HS256"
    jwt_minutos_expiracion: int = 60

    # Entorno de ejecución
    environment: str = "development"

    # extra="ignore": el .env compartido trae variables de Docker y del frontend.
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")


# Instancia única compartida en toda la aplicación
# Uso: from app.config import settings; settings.database_url
settings = Settings()
