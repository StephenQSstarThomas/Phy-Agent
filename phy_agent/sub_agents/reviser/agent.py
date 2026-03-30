"""Reviser agent definition."""

import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types as genai_types

from . import prompt
from ...tools import read_file, write_file, edit_file, bash_execute


def _get_model() -> LiteLlm:
    model_name = os.getenv("REVISER_MODEL", os.getenv("MODEL_NAME", "gpt-4o"))
    return LiteLlm(
        model=f"openai/{model_name}",
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )


reviser_agent = Agent(
    name="reviser",
    model=_get_model(),
    description=(
        "Applies targeted, surgical corrections to a nearly-correct mathematical solution. "
        "Can read, write, and edit solution files to make precise fixes."
    ),
    instruction=prompt.REVISER_PROMPT,
    tools=[read_file, write_file, edit_file, bash_execute],
    output_key="candidate_solution",
    generate_content_config=genai_types.GenerateContentConfig(
        temperature=0.2,
    ),
)
