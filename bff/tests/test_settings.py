from itertools import product
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app.settings import Settings


def test_models_are_trimmed_deduplicated_and_ordered(settings_factory):
    settings = settings_factory(available_models=" deployment-b, ,deployment-a, deployment-b, ")
    assert settings.available_models == ("deployment-b", "deployment-a")
    assert settings.default_model == "deployment-b"


def test_configuration_defaults():
    settings = Settings(
        _env_file=None,
        azure_openai_endpoint="https://example.openai.azure.com",
        available_models="deployment-a",
    )
    assert settings.default_model == "deployment-a"
    assert settings.request_timeout_seconds == 120
    assert settings.provider_timeout_seconds == 60
    assert settings.title_timeout_seconds == 10
    assert settings.max_output_tokens == 4096
    assert settings.max_retries == 2
    assert settings.retry_delay_seconds == 0.5


@pytest.mark.parametrize("models", ["", " , , ", [], [1], None])
def test_nonempty_model_list_required(settings_factory, models):
    with pytest.raises(ValidationError, match="AVAILABLE_MODELS|available_models"):
        settings_factory(available_models=models)


def test_required_settings():
    with pytest.raises(ValidationError, match="AVAILABLE_MODELS|available_models"):
        Settings(_env_file=None)
    with pytest.raises(ValidationError, match="AZURE_OPENAI_ENDPOINT"):
        Settings(_env_file=None, available_models="deployment-a")


def test_provider_defaults_to_azure_and_normalizes(settings_factory):
    assert settings_factory().llm_provider == "azure"
    assert settings_factory(llm_provider="").llm_provider == "azure"
    assert settings_factory(llm_provider=" AZURE ").llm_provider == "azure"
    assert settings_factory(llm_provider=" Ark ", ark_api_key="fake").llm_provider == "ark"
    assert settings_factory(llm_provider=" OpenAI ", openai_api_key="fake").llm_provider == "openai"
    with pytest.raises(ValidationError):
        settings_factory(llm_provider="unknown")


def test_ark_provider_requires_api_key(settings_factory):
    with pytest.raises(ValidationError, match="ARK_API_KEY"):
        settings_factory(llm_provider="ark")
    with pytest.raises(ValidationError, match="ARK_API_KEY"):
        settings_factory(llm_provider="ark", ark_api_key=" ")


def test_ark_provider_does_not_require_azure_endpoint():
    settings = Settings(
        _env_file=None,
        llm_provider="ark",
        ark_api_key="fake-ark-key",
        available_models="doubao-seed-2-1-pro-260915",
    )
    assert settings.azure_openai_endpoint is None
    assert settings.llm_base_url == "https://ark.cn-beijing.volces.com/api/v3/"
    assert isinstance(settings.ark_api_key, SecretStr)
    assert "fake-ark-key" not in repr(settings)
    assert "fake-ark-key" not in settings.model_dump_json()


def test_ark_base_url_normalization(settings_factory):
    settings = settings_factory(
        llm_provider="ark",
        ark_api_key="fake",
        ark_base_url=" https://ark.example.com/api/v3/ ",
    )
    assert settings.ark_base_url == "https://ark.example.com/api/v3"
    assert settings.llm_base_url == "https://ark.example.com/api/v3/"


def test_blank_ark_base_url_uses_configured_default(settings_factory):
    settings = settings_factory(llm_provider="ark", ark_api_key="fake", ark_base_url=" ")
    assert settings.ark_base_url == "https://ark.cn-beijing.volces.com/api/v3"


@pytest.mark.parametrize(
    "base_url",
    [
        "http://ark.example.com/api/v3",
        "https:///missing-host/api/v3",
        "https://ark.example.com",
        "https://ark.example.com/api/v3?key=secret",
        "https://ark.example.com/api/v3#fragment",
        "https://secret@ark.example.com/api/v3",
    ],
)
def test_invalid_ark_base_urls(settings_factory, base_url):
    with pytest.raises(ValidationError, match="ARK_BASE_URL"):
        settings_factory(llm_provider="ark", ark_api_key="fake", ark_base_url=base_url)


def test_invalid_ark_base_url_port(settings_factory):
    with pytest.raises(ValidationError, match="Port"):
        settings_factory(
            llm_provider="ark",
            ark_api_key="fake",
            ark_base_url="https://ark.example.com:invalid/api/v3",
        )


def test_openai_provider_requires_api_key(settings_factory):
    with pytest.raises(ValidationError, match="OPENAI_API_KEY"):
        settings_factory(llm_provider="openai")
    with pytest.raises(ValidationError, match="OPENAI_API_KEY"):
        settings_factory(llm_provider="openai", openai_api_key=" ")


def test_openai_provider_does_not_require_azure_endpoint():
    settings = Settings(
        _env_file=None,
        llm_provider="openai",
        openai_api_key="fake-openai-key",
        available_models="gpt-5",
    )
    assert settings.azure_openai_endpoint is None
    assert settings.llm_base_url == "https://api.openai.com/v1/"
    assert isinstance(settings.openai_api_key, SecretStr)
    assert "fake-openai-key" not in repr(settings)
    assert "fake-openai-key" not in settings.model_dump_json()


def test_openai_base_url_normalization(settings_factory):
    settings = settings_factory(
        llm_provider="openai",
        openai_api_key="fake",
        openai_base_url=" https://openai.example.com/v1/ ",
    )
    assert settings.openai_base_url == "https://openai.example.com/v1"
    assert settings.llm_base_url == "https://openai.example.com/v1/"


def test_blank_openai_base_url_uses_configured_default(settings_factory):
    settings = settings_factory(llm_provider="openai", openai_api_key="fake", openai_base_url=" ")
    assert settings.openai_base_url == "https://api.openai.com/v1"


@pytest.mark.parametrize(
    "base_url",
    [
        "http://openai.example.com/v1",
        "https:///missing-host/v1",
        "https://openai.example.com",
        "https://openai.example.com/v1?key=secret",
        "https://openai.example.com/v1#fragment",
        "https://secret@openai.example.com/v1",
    ],
)
def test_invalid_openai_base_urls(settings_factory, base_url):
    with pytest.raises(ValidationError, match="OPENAI_BASE_URL"):
        settings_factory(llm_provider="openai", openai_api_key="fake", openai_base_url=base_url)


def test_explicit_default_must_be_allowlisted(settings_factory):
    assert settings_factory(default_model=" deployment-b ").default_model == "deployment-b"
    assert settings_factory(default_model=" ").default_model == "deployment-a"
    with pytest.raises(ValidationError, match="DEFAULT_MODEL"):
        settings_factory(default_model="other")


@pytest.mark.parametrize("path", ["", "/", "/openai/v1", "/openai/v1/"])
def test_endpoint_normalization(settings_factory, path):
    settings = settings_factory(azure_openai_endpoint=f"https://example.openai.azure.com{path}")
    assert settings.llm_base_url == "https://example.openai.azure.com/openai/v1/"


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://example.openai.azure.com",
        "https:///missing-host",
        "https://example.openai.azure.com/responses",
        "https://example.openai.azure.com/?secret=hidden",
        "https://example.openai.azure.com/#fragment",
        "https://secret@example.openai.azure.com",
        "https://example.openai.azure.com:invalid",
    ],
)
def test_invalid_endpoints(settings_factory, endpoint):
    with pytest.raises(ValidationError):
        settings_factory(azure_openai_endpoint=endpoint)


@pytest.mark.parametrize(
    "value,expected",
    [
        (None, None),
        (" ", None),
        (" https://SEARCH.example/ ", "https://search.example"),
        ("http://localhost:8080/searx/", "http://localhost:8080/searx"),
    ],
)
def test_search_url_normalization(settings_factory, value, expected):
    assert settings_factory(searxng_url=value).searxng_url == expected


@pytest.mark.parametrize(
    "value",
    [
        "ftp://example.org",
        "https:///missing",
        "https://user:secret@example.org",
        "https://example.org/?key=secret",
        "https://example.org/#secret",
        "https://example.org?",
        "https://example.org#",
        "http://example.org:invalid",
        "https://example.org/space path",
        "https://example.org\\@evil.org",
    ],
)
def test_invalid_search_urls_hide_input(settings_factory, value):
    with pytest.raises(ValidationError) as failure:
        settings_factory(searxng_url=value)
    assert value not in str(failure.value)


@pytest.mark.parametrize(
    "present",
    [combination for combination in product([False, True], repeat=3) if 0 < sum(combination) < 3],
)
def test_every_partial_spn_configuration_is_rejected(settings_factory, present):
    names = ("azure_tenant_id", "azure_client_id", "azure_client_secret")
    with pytest.raises(ValidationError, match="Set all"):
        settings_factory(
            **{name: "example" for name, enabled in zip(names, present, strict=True) if enabled}
        )


def test_empty_credentials_are_absent_and_secrets_are_hidden(settings_factory):
    empty = settings_factory(azure_tenant_id=" ", azure_client_id="", azure_client_secret=" ")
    assert empty.azure_tenant_id is empty.azure_client_id is empty.azure_client_secret is None
    settings = settings_factory(
        azure_tenant_id=" tenant ", azure_client_id=" client ", azure_client_secret="fake-secret"
    )
    assert settings.azure_tenant_id == "tenant"
    assert settings.azure_client_id == "client"
    assert isinstance(settings.azure_client_secret, SecretStr)
    assert "fake-secret" not in repr(settings)
    assert "fake-secret" not in settings.model_dump_json()


@pytest.mark.parametrize(
    "override",
    [
        {"request_timeout_seconds": 0},
        {"provider_timeout_seconds": -1},
        {"request_timeout_seconds": float("inf")},
        {"provider_timeout_seconds": float("nan")},
        {"title_timeout_seconds": 0},
        {"title_timeout_seconds": -1},
        {"title_timeout_seconds": float("inf")},
        {"title_timeout_seconds": float("nan")},
        {"title_timeout_seconds": 3601},
        {"max_output_tokens": 0},
        {"max_retries": -1},
        {"max_retries": 6},
        {"retry_delay_seconds": -1},
    ],
)
def test_invalid_limits(settings_factory, override):
    with pytest.raises(ValidationError):
        settings_factory(**override)


def test_environment_overrides_dotenv(monkeypatch):
    fixture = Path(__file__).parent / "fixtures" / "settings.env"
    dotenv = Settings(_env_file=fixture)
    assert dotenv.available_models == ("dotenv-first", "dotenv-second")
    assert dotenv.max_output_tokens == 2048
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://env-example.openai.azure.com")
    monkeypatch.setenv("AVAILABLE_MODELS", " env-first,env-second,env-first ")
    monkeypatch.setenv("DEFAULT_MODEL", "env-second")
    monkeypatch.setenv("MAX_OUTPUT_TOKENS", "1024")
    monkeypatch.setenv("TITLE_TIMEOUT_SECONDS", "3.5")
    settings = Settings(_env_file=fixture)
    assert settings.azure_openai_endpoint == "https://env-example.openai.azure.com"
    assert settings.available_models == ("env-first", "env-second")
    assert settings.default_model == "env-second"
    assert settings.max_output_tokens == 1024
    assert settings.title_timeout_seconds == 3.5


def test_configuration_errors_do_not_print_secret(settings_factory):
    with pytest.raises(ValidationError) as failure:
        settings_factory(azure_client_secret="must-not-be-printed")
    assert "must-not-be-printed" not in str(failure.value)
