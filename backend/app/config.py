"""Configuracion diferida: importar la API no abre conexiones ni requiere secretos."""
from functools import lru_cache
from pathlib import Path
import re
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )
    NEON_READONLY_URL: SecretStr
    GROQ_API_KEY: SecretStr
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    DB_SCHEMA: str = "public"
    ALLOWED_TABLES: str = "dim_product,dim_customer,dim_date,fact_sales"
    MAX_ROWS: int = Field(default=100, ge=1, le=1000)
    STATEMENT_TIMEOUT_MS: int = Field(default=30000, ge=100, le=60000)
    MAX_AGENT_STEPS: int = Field(default=18, ge=4, le=30)

    @field_validator("DB_SCHEMA")
    @classmethod
    def valid_schema(cls, value):
        if not re.fullmatch(r"[a-z_][a-z0-9_]*", value):
            raise ValueError("Nombre de esquema invalido")
        return value

    @field_validator("ALLOWED_TABLES")
    @classmethod
    def valid_tables(cls, value):
        names = [v.strip() for v in value.split(",")]
        if not names or any(not re.fullmatch(r"[a-z_][a-z0-9_]*", v) for v in names):
            raise ValueError("Lista de tablas invalida")
        return ",".join(names)

    @property
    def tables(self):
        return self.ALLOWED_TABLES.split(",")

@lru_cache
def get_settings():
    return Settings()
