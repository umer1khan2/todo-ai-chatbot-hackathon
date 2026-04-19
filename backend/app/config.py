# from pydantic import field_validator
# from pydantic_settings import BaseSettings, SettingsConfigDict


# class Settings(BaseSettings):
#     DATABASE_URL: str
#     BETTER_AUTH_SECRET: str
#     ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]
#     ENVIRONMENT: str = "development"

#     model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

#     @field_validator("ALLOWED_ORIGINS", mode="before")
#     @classmethod
#     def parse_allowed_origins(cls, v):
#         if isinstance(v, str):
#             return [origin.strip() for origin in v.split(",") if origin.strip()]
#         return v

#     @field_validator("BETTER_AUTH_SECRET")
#     @classmethod
#     def secret_must_be_long_enough(cls, v: str) -> str:
#         if len(v) < 32:
#             raise ValueError("BETTER_AUTH_SECRET must be at least 32 characters")
#         return v


# settings = Settings()

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    BETTER_AUTH_SECRET: str
    BETTER_AUTH_URL: str
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]
    ENVIRONMENT: str = "development"

    # Phase III — AI chatbot
    OPENAI_API_KEY: str = ""
    AGENT_MODEL: str = "gpt-4o-mini"
    AGENT_TIMEOUT_SECONDS: int = 25
    INTERNAL_API_URL: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("BETTER_AUTH_SECRET")
    @classmethod
    def secret_must_be_long_enough(cls, v: str) -> str:
        if len(v) < 32:
            raise ValueError("BETTER_AUTH_SECRET must be at least 32 characters")
        return v


settings = Settings()