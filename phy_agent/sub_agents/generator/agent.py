"""Generator agent definition."""

import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.genai import types as genai_types

from . import prompt
from ...tools import read_file, write_file, list_directory, bash_execute


def _get_model() -> LiteLlm:
    model_name = os.getenv("GENERATOR_MODEL", os.getenv("MODEL_NAME", "gpt-4o"))
    return LiteLlm(
        model=f"openai/{model_name}",
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL"),
    )


generator_agent = Agent(
    name="generator",
    model=_get_model(),
    description=(
        "Proposes a complete mathematical solution or proof from scratch. "
        "Can read problem files, execute computations, and write solutions."
    ),
    instruction=prompt.GENERATOR_PROMPT,
    tools=[read_file, write_file, list_directory, bash_execute],
    output_key="candidate_solution",
    generate_content_config=genai_types.GenerateContentConfig(
        temperature=0.7,
    ),
)
