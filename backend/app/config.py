from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DocMine API"
    environment: str = "dev"
    database_url: str = "postgresql+psycopg://docmine:docmine@localhost:5432/docmine"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()