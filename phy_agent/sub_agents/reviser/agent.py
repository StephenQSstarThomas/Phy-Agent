"""Reviser agent definition."""

from google.adk.agents import Agent
from google.genai import types as genai_types

from . import prompt
from ...llm_config import get_small_model
from ...tools import read_file, write_file, edit_file, bash_execute


reviser_agent = Agent(
    name="reviser",
    model=get_small_model(),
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
