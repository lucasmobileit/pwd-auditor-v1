from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    BEYONDTRUST_API_URL: str
    BEYONDTRUST_API_KEY: str
    BEYONDTRUST_RUNAS_USER: str
    BEYONDTRUST_TIMEOUT: int = 30
    BEYONDTRUST_WEBHOOK_URL: str | None = None
    PORT: int = 8000
    HOST: str = "127.0.0.1"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
