"""Verifier agent definition."""

import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types as genai_types

from . import prompt
from ...models import VerificationResult
from ...tools import read_file, bash_execute


def _get_model() -> LiteLlm:
    model_name = os.getenv("VERIFIER_MODEL", os.getenv("MODEL_NAME", "gpt-4o"))
    return LiteLlm(
        model=f"openai/{model_name}",
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )


verifier_agent = Agent(
    name="verifier",
    model=_get_model(),
    description=(
        "Critically evaluates a candidate mathematical solution for correctness. "
        "Returns structured JSON with status (CORRECT / CRITICALLY_FLAWED / MINOR_FIXES_NEEDED) "
        "and detailed feedback."
    ),
    instruction=prompt.VERIFIER_PROMPT,
    tools=[read_file, bash_execute],
    output_schema=VerificationResult,
    output_key="verification_result",
    generate_content_config=genai_types.GenerateContentConfig(
        temperature=0.1,
    ),
)
