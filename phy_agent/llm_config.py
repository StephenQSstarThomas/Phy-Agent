"""Shared LLM configuration.

Reads from environment variables:
    OPENAI_API_KEY            — required, your third-party API key
    OPENAI_BASE_URL           — e.g. https://yunwu.ai  (auto-appends /v1)
    OPENAI_MODEL              — main model name, default gpt-4o
    OPENAI_SMALL_FAST_MODEL   — lighter model for verifier/reviser (optional)
"""

import os

import litellm
from google.adk.models.lite_llm import LiteLlm

# Let litellm silently drop params unsupported by certain models
# (e.g. gpt-5 rejects temperature != 1)
litellm.drop_params = True


def _normalize_base_url(url: str | None) -> str | None:
    """Ensure base_url ends with /v1 for OpenAI-compatible APIs."""
    if not url:
        return None
    url = url.rstrip("/")
    if not url.endswith("/v1"):
        url += "/v1"
    return url


def get_model(override_env: str | None = None) -> LiteLlm:
    """Build a LiteLlm instance from environment variables.

    Args:
        override_env: Optional env var name to check first
                      (e.g. "GENERATOR_MODEL"). Falls back to
                      OPENAI_MODEL -> "gpt-4o".
    """
    model_name = None
    if override_env:
        model_name = os.getenv(override_env)
    if not model_name:
        model_name = os.getenv("OPENAI_MODEL", "gpt-4o")

    return LiteLlm(
        model=f"openai/{model_name}",
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=_normalize_base_url(os.getenv("OPENAI_BASE_URL")),
    )


def get_small_model() -> LiteLlm:
    """Build a LiteLlm instance using OPENAI_SMALL_FAST_MODEL,
    falling back to OPENAI_MODEL."""
    model_name = os.getenv(
        "OPENAI_SMALL_FAST_MODEL",
        os.getenv("OPENAI_MODEL", "gpt-4o"),
    )
    return LiteLlm(
        model=f"openai/{model_name}",
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=_normalize_base_url(os.getenv("OPENAI_BASE_URL")),
    )
