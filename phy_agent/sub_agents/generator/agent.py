"""Generator agent definition."""

from google.adk.agents import Agent
from google.genai import types as genai_types

from . import prompt
from ...llm_config import get_model
from ...tools import read_file, write_file, list_directory, bash_execute


generator_agent = Agent(
    name="generator",
    model=get_model("GENERATOR_MODEL"),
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
