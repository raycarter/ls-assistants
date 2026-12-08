from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.tools.web_search import _normalize_base_url

BFF_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ARK_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"


def _normalize_https_base_url(value: object, *, default: str, env_name: str) -> object:
    if not isinstance(value, str):
        return value
    value = value.strip() or default
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
        or not url.path
    ):
        raise ValueError(
            f"{env_name} must be an HTTPS base URL with a path, without "
            "credentials, query or fragment"
        )
    _ = url.port
    return f"https://{url.netloc}{url.path}".rstrip("/")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BFF_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    llm_provider: Literal["azure", "ark", "openai"] = "azure"
    azure_openai_endpoint: str | None = None
    available_models: Annotated[tuple[str, ...], NoDecode]
    default_model: str | None = None
    azure_tenant_id: str | None = None
    azure_client_id: str | None = None
    azure_client_secret: SecretStr | None = None
    ark_base_url: str = DEFAULT_ARK_BASE_URL
    ark_api_key: SecretStr | None = None
    openai_base_url: str = DEFAULT_OPENAI_BASE_URL
    openai_api_key: SecretStr | None = None
    searxng_url: str | None = None
    request_timeout_seconds: float = Field(default=120, gt=0, le=3600, allow_inf_nan=False)
    provider_timeout_seconds: float = Field(default=60, gt=0, le=3600, allow_inf_nan=False)
    title_timeout_seconds: float = Field(default=10, gt=0, le=3600, allow_inf_nan=False)
    max_output_tokens: int = Field(default=4096, ge=1)
    max_retries: int = Field(default=2, ge=0, le=5)
    retry_delay_seconds: float = Field(default=0.5, ge=0, le=10, allow_inf_nan=False)

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: object) -> object:
        return value.strip().lower() or "azure" if isinstance(value, str) else value

    @field_validator("azure_openai_endpoint")
    @classmethod
    def validate_endpoint(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
            or url.path.rstrip("/") not in ("", "/openai/v1")
        ):
            raise ValueError("AZURE_OPENAI_ENDPOINT must be an HTTPS resource or /openai/v1 URL")
        # Validate malformed ports without retaining credentials or arbitrary paths.
        _ = url.port
        return f"https://{url.netloc}"

    @field_validator("ark_base_url", mode="before")
    @classmethod
    def validate_ark_base_url(cls, value: object) -> object:
        return _normalize_https_base_url(
            value, default=DEFAULT_ARK_BASE_URL, env_name="ARK_BASE_URL"
        )

    @field_validator("openai_base_url", mode="before")
    @classmethod
    def validate_openai_base_url(cls, value: object) -> object:
        return _normalize_https_base_url(
            value, default=DEFAULT_OPENAI_BASE_URL, env_name="OPENAI_BASE_URL"
        )

    @field_validator("available_models", mode="before")
    @classmethod
    def parse_models(cls, value: object) -> tuple[str, ...]:
        if isinstance(value, str):
            value = value.split(",")
        if not isinstance(value, (list, tuple)) or any(
            not isinstance(model, str) for model in value
        ):
            raise ValueError("AVAILABLE_MODELS must be a comma-separated list of deployment names")
        models = tuple(dict.fromkeys(model.strip() for model in value if model.strip()))
        if not models:
            raise ValueError("AVAILABLE_MODELS must contain at least one deployment name")
        return models

    @field_validator(
        "default_model", "azure_tenant_id", "azure_client_id", "searxng_url", mode="before"
    )
    @classmethod
    def trim_optional(cls, value: object) -> object:
        return (value.strip() or None) if isinstance(value, str) else value

    @field_validator("azure_client_secret", "ark_api_key", "openai_api_key", mode="before")
    @classmethod
    def empty_secret(cls, value: object) -> object:
        raw = value.get_secret_value() if isinstance(value, SecretStr) else value
        return None if isinstance(raw, str) and not raw.strip() else value

    @field_validator("searxng_url")
    @classmethod
    def validate_search_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        try:
            return _normalize_base_url(value)
        except ValueError:
            raise ValueError(
                "SEARXNG_URL must be an HTTP(S) base URL without credentials, query or fragment"
            ) from None

    @model_validator(mode="after")
    def validate_configuration(self) -> Self:
        if self.llm_provider == "ark":
            if self.ark_api_key is None:
                raise ValueError("ARK_API_KEY is required when LLM_PROVIDER is ark")
        elif self.llm_provider == "openai":
            if self.openai_api_key is None:
                raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER is openai")
        else:
            if self.azure_openai_endpoint is None:
                raise ValueError("AZURE_OPENAI_ENDPOINT is required when LLM_PROVIDER is azure")
            credentials = (self.azure_tenant_id, self.azure_client_id, self.azure_client_secret)
            if any(value is not None for value in credentials) and not all(
                value is not None for value in credentials
            ):
                raise ValueError(
                    "Set all of AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, or none"
                )
        if self.default_model is None:
            self.default_model = self.available_models[0]
        elif self.default_model not in self.available_models:
            raise ValueError("DEFAULT_MODEL must be included in AVAILABLE_MODELS")
        return self

    @property
    def llm_base_url(self) -> str:
        if self.llm_provider == "ark":
            return f"{self.ark_base_url}/"
        if self.llm_provider == "openai":
            return f"{self.openai_base_url}/"
        if self.azure_openai_endpoint is None:
            raise ValueError("AZURE_OPENAI_ENDPOINT is not configured")
        return f"{self.azure_openai_endpoint}/openai/v1/"


def load_settings() -> Settings:
    """Load configuration from environment variables and the optional .env file."""
    # Pylance uses Pydantic's generated __init__, which does not know that
    # BaseSettings fills required fields from env/dotenv during validation.
    return Settings()  # pyright: ignore[reportCallIssue]
