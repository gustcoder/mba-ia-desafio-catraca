from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    database_url: str = "postgresql+psycopg://catraca:catraca@db:5432/catraca"
    partner_api_key: str = "catraca-partner-dev-key"
    gateway_delay_scale: float = 1.0
    session_ttl_days: int = 7
    session_cookie_name: str = "catraca_session"
    cookie_secure: bool = False
    timezone: str = "America/Sao_Paulo"


@lru_cache
def get_settings() -> Settings:
    return Settings()
