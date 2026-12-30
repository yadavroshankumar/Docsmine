from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DocMine API"
    environment: str = "dev"
    database_url: str = "postgresql+psycopg://docmine:docmine@localhost:5432/docmine"

    model_config = SettingsConfigDict(env_file=".env")
    secret_key: str = "dev-only-change-me"
    access_token_expire_minutes: int = 60
    encryption_key: str = ""
    upload_dir: str = "uploads"
    max_upload_mb: int = 50


settings = Settings()