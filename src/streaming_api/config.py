from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration settings for the application.
    Variables defined here will be loaded from the environment file specified in environment variable or default ".env".
    """

    app_name: str = "Streaming API"
    environment: str = "development"

    api_key: str = "StreamingAPIKey"
    llm_model: str = "demo-model"

    rate_limit: int = 10
    rate_window_seconds: int = 60

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
