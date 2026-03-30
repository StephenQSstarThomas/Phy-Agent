"""ADK entry point — defines root_agent for `adk web` and `adk run`.

Environment variables are read from the system environment (not .env files).
Export before running:
    export OPENAI_API_KEY=sk-...
    export MODEL_NAME=gpt-4o
"""

import os

from .sub_agents import generator_agent, verifier_agent, reviser_agent
from .orchestrator import SolverOrchestrator

root_agent = SolverOrchestrator(
    name="solver_orchestrator",
    description=(
        "Orchestrates the Generate -> Verify -> Revise loop for mathematical "
        "problem solving. Coordinates three specialist sub-agents."
    ),
    sub_agents=[generator_agent, verifier_agent, reviser_agent],
    max_attempts=int(os.getenv("MAX_ATTEMPTS", "10")),
)
