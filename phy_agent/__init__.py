"""Phy-Agent: Mathematical problem-solving multi-agent framework.

Environment variables are read from the system environment.
Export them before running:
    export OPENAI_API_KEY=sk-...
    export MODEL_NAME=gpt-4o          # optional, default gpt-4o
    export OPENAI_BASE_URL=https://... # optional
    export MAX_ATTEMPTS=10             # optional, default 10
"""

from . import agent  # noqa: F401 — triggers agent construction on import
