#!/usr/bin/env python3
"""CLI runner for the Phy-Agent mathematical problem-solving framework.

Environment variables are read from the system environment.
Export before running:
    export OPENAI_API_KEY=sk-...
    export OPENAI_BASE_URL=https://yunwu.ai   # auto-appends /v1
    export OPENAI_MODEL=gpt-4o                # optional, default gpt-4o
    export OPENAI_SMALL_FAST_MODEL=gpt-4o     # optional, for verifier/reviser
    export MAX_ATTEMPTS=10                    # optional, default 10
"""

import argparse
import asyncio
import logging
import os
import sys


def setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Quiet noisy libraries
    if not verbose:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("litellm").setLevel(logging.WARNING)
        logging.getLogger("openai").setLevel(logging.WARNING)


async def run_solver(problem: str, max_attempts: int) -> None:
    from google.adk.runners import InMemoryRunner, RunConfig
    from google.genai import types

    from phy_agent.agent import root_agent

    root_agent.max_attempts = max_attempts

    runner = InMemoryRunner(agent=root_agent, app_name="phy_agent")

    # Create session on the runner's own internal session service
    session = await runner.session_service.create_session(
        app_name="phy_agent",
        user_id="user",
        session_id="session_1",
        state={
            "problem": problem,
            "verifier_feedback": "None (first attempt)",
        },
    )

    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=f"Solve this problem:\n\n{problem}")],
    )

    run_config = RunConfig(max_llm_calls=max_attempts * 6)

    print("=" * 70)
    print("  PHY-AGENT: Mathematical Problem Solver")
    print("=" * 70)
    print(f"\nModel: {os.getenv('OPENAI_MODEL', 'gpt-4o')}")
    print(f"Max attempts: {max_attempts}")
    print(f"\nProblem:\n{problem}")
    print("-" * 70)

    async for event in runner.run_async(
        user_id="user",
        session_id=session.id,
        new_message=user_message,
        run_config=run_config,
    ):
        # Orchestrator status messages
        if event.author == "solver_orchestrator" and event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"\n{part.text}")

        # Generator / Reviser output previews
        if event.author in ("generator", "reviser") and event.content and event.content.parts:
            for part in event.content.parts:
                if part.text and len(part.text) > 20:
                    preview = part.text[:300] + "..." if len(part.text) > 300 else part.text
                    print(f"\n  [{event.author}] {preview}")

        # Verifier verdicts
        if event.author == "verifier" and event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    preview = part.text[:400] + "..." if len(part.text) > 400 else part.text
                    print(f"\n  [verifier] {preview}")

        # Tool calls
        func_calls = event.get_function_calls()
        if func_calls:
            for fc in func_calls:
                print(f"    -> tool: {fc.name}({', '.join(f'{k}=...' for k in (fc.args or {}))})")

    print("\n" + "=" * 70)
    print("  DONE")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description="Phy-Agent: Mathematical Problem Solver",
    )
    parser.add_argument(
        "--problem",
        type=str,
        required=True,
        help="Path to a problem file (.txt/.tex) or an inline problem string.",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=int(os.getenv("MAX_ATTEMPTS", "10")),
        help="Maximum verification attempts (default: 10).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Override OPENAI_MODEL (e.g. gpt-4o, deepseek-chat).",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug logging.",
    )

    args = parser.parse_args()
    setup_logging(args.verbose)

    # Override model if specified via CLI
    if args.model:
        os.environ["OPENAI_MODEL"] = args.model

    # Validate API key
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable is not set.", file=sys.stderr)
        print("Run: export OPENAI_API_KEY=sk-...", file=sys.stderr)
        sys.exit(1)

    # Read problem from file or inline string
    problem_input = args.problem
    if os.path.isfile(problem_input):
        with open(problem_input, "r", encoding="utf-8") as f:
            problem = f.read().strip()
        print(f"Read problem from: {problem_input}")
    else:
        problem = problem_input

    if not problem:
        print("ERROR: Empty problem.", file=sys.stderr)
        sys.exit(1)

    asyncio.run(run_solver(problem, args.max_attempts))


if __name__ == "__main__":
    main()
