from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="FDS_",
        extra="ignore",
        frozen=True,
    )

    app_name: str = "FDS Validator API"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    docs_enabled: bool = True
    api_v1_prefix: str = Field(default="/api/v1", pattern=r"^/[^\s]+$")
    database_url: SecretStr = SecretStr(
        "postgresql+asyncpg://fds_validator:fds_validator@localhost:5432/fds_validator"
    )
    jwt_private_key_path: Path = Path("secrets/jwt-private.pem")
    jwt_public_key_path: Path = Path("secrets/jwt-public.pem")
    jwt_issuer: str = "fds-validator-api"
    jwt_audience: str = "fds-validator-web"
    access_token_expire_seconds: int = Field(default=604800, ge=60)
    access_token_cookie_name: str = Field(default="fds_access_token", min_length=1)
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    cors_allow_all: bool = False
    auth_rate_limit_requests: int = Field(default=10, ge=1)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1)
    analysis_rate_limit_requests: int = Field(default=5, ge=1)
    analysis_rate_limit_window_seconds: int = Field(default=60, ge=1)
    analysis_concurrency_limit: int = Field(default=1, ge=1, le=8)
    pdf_max_size_bytes: int = Field(default=50 * 1024 * 1024, ge=1)
    pdf_max_pages: int = Field(default=100, ge=1)
    analysis_timeout_seconds: float = Field(default=60, gt=0)
    multipart_max_overhead_bytes: int = Field(default=64 * 1024, ge=1024)
    ocr_enabled: bool = True
    ocr_dpi: int = Field(default=300, ge=150, le=600)
    ocr_language: str = Field(default="por", pattern=r"^[a-z]{3}(?:\+[a-z]{3})*$")
    ocr_page_timeout_seconds: float = Field(default=20, gt=0, le=120)
    ocr_min_confidence: float = Field(default=0.75, ge=0, le=1)
    ai_enabled: bool = False
    ai_max_context_chars: int = Field(default=4000, ge=300, le=12000)
    ai_min_confidence: float = Field(default=0.8, ge=0, le=1)
    ai_provider_name: str = Field(default="openai-compatible", min_length=1)
    ai_endpoint: str = ""
    ai_api_key: SecretStr = SecretStr("")
    ai_model: str = ""
    ai_timeout_seconds: float = Field(default=20, gt=0, le=120)
    ai_input_cost_per_million_tokens: float | None = Field(default=None, ge=0)
    ai_output_cost_per_million_tokens: float | None = Field(default=None, ge=0)
    ai_retention_zero_confirmed: bool = False
    ai_no_training_confirmed: bool = False
    ai_data_processing_approved: bool = False

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, origins: list[str]) -> list[str]:
        if not origins or "*" in origins:
            raise ValueError("CORS exige ao menos uma origem explícita e não aceita '*'.")
        return origins

    @model_validator(mode="after")
    def validate_cookie_settings(self) -> "Settings":
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("Cookies SameSite=None exigem Secure=true.")
        if self.environment == "production" and not self.cookie_secure:
            raise ValueError("Produção exige cookies Secure=true.")
        if self.ai_enabled:
            self._validate_ai_settings()
        return self

    def _validate_ai_settings(self) -> None:
        endpoint = urlsplit(self.ai_endpoint)
        if endpoint.scheme not in {"http", "https"} or not endpoint.netloc:
            raise ValueError("IA habilitada exige FDS_AI_ENDPOINT HTTP(S) válido.")
        if self.environment == "production" and endpoint.scheme != "https":
            raise ValueError("IA em produção exige endpoint HTTPS.")
        if not self.ai_model.strip():
            raise ValueError("IA habilitada exige FDS_AI_MODEL.")
        confirmations = (
            self.ai_retention_zero_confirmed,
            self.ai_no_training_confirmed,
            self.ai_data_processing_approved,
        )
        if not all(confirmations):
            raise ValueError(
                "IA habilitada exige confirmação de retenção zero, não treinamento e "
                "processamento de dados aprovado."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()
