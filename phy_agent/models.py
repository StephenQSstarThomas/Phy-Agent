"""Pydantic models for the Phy-Agent framework."""

from enum import Enum
from pydantic import BaseModel, Field
from typing import Literal


class VerificationStatus(str, Enum):
    """Status returned by the Verifier agent."""
    CORRECT = "CORRECT"
    CRITICALLY_FLAWED = "CRITICALLY_FLAWED"
    MINOR_FIXES_NEEDED = "MINOR_FIXES_NEEDED"


class VerificationResult(BaseModel):
    """Structured output from the Verifier agent."""
    status: Literal["CORRECT", "CRITICALLY_FLAWED", "MINOR_FIXES_NEEDED"] = Field(
        description="Evaluation status: CORRECT if the solution is correct, "
        "CRITICALLY_FLAWED if it needs a completely new approach, "
        "MINOR_FIXES_NEEDED if small corrections can fix it."
    )
    feedback: str = Field(
        description="Detailed critique or reasoning for the chosen status. "
        "If CORRECT, explain why the solution is valid. "
        "If flawed, explain specifically what is wrong and what needs to change."
    )
