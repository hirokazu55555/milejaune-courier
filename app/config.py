from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    wp_base_url: str = Field(..., description="WordPress site URL without trailing slash")
    wp_username: str = Field(..., description="WordPress username")
    wp_app_password: str = Field(..., description="WordPress application password")

    @property
    def wp_api_root(self) -> str:
        return self.wp_base_url.rstrip("/") + "/wp-json/wp/v2"


@lru_cache
def get_settings() -> Settings:
    return Settings()
