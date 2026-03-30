"""Verifier agent definition."""

from google.adk.agents import Agent
from google.genai import types as genai_types

from . import prompt
from ...llm_config import get_small_model
from ...models import VerificationResult
from ...tools import read_file, bash_execute


verifier_agent = Agent(
    name="verifier",
    model=get_small_model(),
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
