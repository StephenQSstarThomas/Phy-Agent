"""Custom BaseAgent orchestrator implementing the Generate → Verify → Revise loop."""

from __future__ import annotations

import json
import logging
import os
from typing import AsyncGenerator

from google.genai import types
from typing_extensions import override

from google.adk.agents.base_agent import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events.event import Event
from google.adk.events.event_actions import EventActions

from .models import VerificationStatus

logger = logging.getLogger(__name__)


class SolverOrchestrator(BaseAgent):
    """Orchestrator that runs the Generate → Verify → Branch → Revise state machine.

    Expects sub_agents in order: [generator, verifier, reviser].
    Reads the problem from session.state["problem"].
    """

    max_attempts: int = 10

    @property
    def _generator(self) -> BaseAgent:
        return self.sub_agents[0]

    @property
    def _verifier(self) -> BaseAgent:
        return self.sub_agents[1]

    @property
    def _reviser(self) -> BaseAgent:
        return self.sub_agents[2]

    def _emit_status(self, message: str) -> Event:
        """Create a status event for logging."""
        logger.info(message)
        return Event(
            author=self.name,
            content=types.Content(
                role="model",
                parts=[types.Part.from_text(text=message)],
            ),
        )

    def _update_state(self, ctx: InvocationContext, updates: dict) -> Event:
        """Update session state and emit a state_delta event."""
        for key, value in updates.items():
            ctx.session.state[key] = value
        return Event(
            author=self.name,
            actions=EventActions(state_delta=updates),
        )

    def _parse_verification(self, ctx: InvocationContext) -> tuple[str, str]:
        """Parse verification result from session state.

        Returns (status, feedback) tuple. Handles both structured output
        (dict/JSON) and raw text responses with fallback parsing.
        """
        raw = ctx.session.state.get("verification_result", "")

        # If output_schema worked, it's already a dict
        if isinstance(raw, dict):
            status = raw.get("status", "CRITICALLY_FLAWED")
            feedback = raw.get("feedback", "No feedback provided.")
            return status, feedback

        # Try parsing as JSON string
        text = str(raw).strip()
        try:
            parsed = json.loads(text)
            status = parsed.get("status", "CRITICALLY_FLAWED")
            feedback = parsed.get("feedback", "No feedback provided.")
            return status, feedback
        except (json.JSONDecodeError, TypeError):
            pass

        # Fallback: look for status keywords in text
        text_upper = text.upper()
        if "CORRECT" in text_upper and "FLAWED" not in text_upper and "FIXES" not in text_upper:
            return VerificationStatus.CORRECT, text
        elif "MINOR_FIXES_NEEDED" in text_upper or "MINOR FIXES" in text_upper:
            return VerificationStatus.MINOR_FIXES_NEEDED, text
        else:
            return VerificationStatus.CRITICALLY_FLAWED, text

    @override
    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        problem = state.get("problem", "")

        if not problem:
            yield self._emit_status("ERROR: No problem provided in session state.")
            return

        max_attempts = int(os.getenv("MAX_ATTEMPTS", str(self.max_attempts)))
        attempt_count = 0

        # Initialize state for sub-agent instruction templates
        if "verifier_feedback" not in state:
            yield self._update_state(ctx, {"verifier_feedback": "None (first attempt)"})

        # --- Step 2: Initial Generation ---
        yield self._emit_status(
            f"[Orchestrator] Step 1: Calling Generator (attempt {attempt_count + 1}/{max_attempts})..."
        )
        async for event in self._generator.run_async(ctx):
            yield event

        # --- Step 3-4: Verification Loop ---
        while attempt_count < max_attempts:
            # Step 3: Verify
            yield self._emit_status(
                f"[Orchestrator] Step 2: Calling Verifier (attempt {attempt_count + 1}/{max_attempts})..."
            )
            async for event in self._verifier.run_async(ctx):
                yield event

            attempt_count += 1
            status, feedback = self._parse_verification(ctx)

            yield self._emit_status(
                f"[Orchestrator] Verifier returned: {status} (attempt {attempt_count}/{max_attempts})"
            )

            # Step 4: Branching
            if status == VerificationStatus.CORRECT:
                # Success — save final solution
                solution = state.get("candidate_solution", "")
                output_path = os.path.join(os.getcwd(), "final_solution.txt")
                try:
                    with open(output_path, "w", encoding="utf-8") as f:
                        f.write(str(solution))
                    yield self._emit_status(
                        f"[Orchestrator] SOLVED! Final solution saved to {output_path}"
                    )
                except Exception as e:
                    yield self._emit_status(
                        f"[Orchestrator] SOLVED! (Warning: could not save file: {e})"
                    )

                yield Event(
                    author=self.name,
                    content=types.Content(
                        role="model",
                        parts=[types.Part.from_text(
                            text=f"**Problem solved in {attempt_count} attempt(s)!**\n\n{solution}"
                        )],
                    ),
                    actions=EventActions(escalate=True),
                )
                return

            elif status == VerificationStatus.CRITICALLY_FLAWED:
                if attempt_count >= max_attempts:
                    break

                yield self._update_state(ctx, {"verifier_feedback": feedback})
                yield self._emit_status(
                    f"[Orchestrator] Solution critically flawed. Regenerating from scratch..."
                )
                async for event in self._generator.run_async(ctx):
                    yield event

            elif status == VerificationStatus.MINOR_FIXES_NEEDED:
                if attempt_count >= max_attempts:
                    break

                yield self._update_state(ctx, {"verifier_feedback": feedback})
                yield self._emit_status(
                    f"[Orchestrator] Minor fixes needed. Calling Reviser..."
                )
                async for event in self._reviser.run_async(ctx):
                    yield event

            else:
                # Unknown status — treat as critically flawed
                if attempt_count >= max_attempts:
                    break

                yield self._update_state(ctx, {"verifier_feedback": feedback})
                yield self._emit_status(
                    f"[Orchestrator] Unknown status '{status}'. Regenerating..."
                )
                async for event in self._generator.run_async(ctx):
                    yield event

        # --- Step 5: Termination ---
        best_solution = state.get("candidate_solution", "No solution generated.")
        output_path = os.path.join(os.getcwd(), "final_solution.txt")
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(str(best_solution))
        except Exception:
            pass

        yield Event(
            author=self.name,
            content=types.Content(
                role="model",
                parts=[types.Part.from_text(
                    text=(
                        f"**Solution not found within {max_attempts} attempts.**\n\n"
                        f"Best candidate solution:\n{best_solution}"
                    )
                )],
            ),
            actions=EventActions(escalate=True),
        )
