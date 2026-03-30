# Phy-Agent

A mathematical problem-solving multi-agent framework built with [Google Agent Development Kit (ADK)](https://google.github.io/adk-docs/).

Three specialist LLM agents — **Generator**, **Verifier**, and **Reviser** — are coordinated by a custom orchestrator in an iterative **Generate -> Verify -> Revise** loop to solve complex mathematical problems.

## Architecture

```
                        ┌───────────────────────┐
                        │  SolverOrchestrator    │
                        │  (Custom BaseAgent)    │
                        └──────────┬────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              │                    │                     │
     ┌────────▼────────┐  ┌───────▼────────┐  ┌────────▼────────┐
     │   Generator      │  │   Verifier      │  │   Reviser        │
     │   (LlmAgent)     │  │   (LlmAgent)    │  │   (LlmAgent)     │
     │                  │  │                  │  │                  │
     │ Tools:           │  │ Tools:           │  │ Tools:           │
     │ - read_file      │  │ - read_file      │  │ - read_file      │
     │ - write_file     │  │ - bash_execute   │  │ - write_file     │
     │ - list_directory │  │                  │  │ - edit_file      │
     │ - bash_execute   │  │ Output:          │  │ - bash_execute   │
     │                  │  │ - Structured JSON │  │                  │
     └─────────────────┘  │   (Pydantic)     │  └─────────────────┘
                           └─────────────────┘
```

### Orchestration Flow

```
1. Read problem -> Initialize state
2. Call Generator -> Produce candidate solution
3. Call Verifier -> Evaluate solution
4. Branch on verdict:
   ├─ CORRECT            -> Save final_solution.txt, exit
   ├─ CRITICALLY_FLAWED  -> Route feedback to Generator (new approach), goto 3
   └─ MINOR_FIXES_NEEDED -> Route feedback to Reviser (targeted fix), goto 3
5. If max_attempts exhausted -> Save best solution, exit with warning
```

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/StephenQSstarThomas/Phy-Agent.git
cd Phy-Agent
uv sync        # or: pip install -e .
```

> Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

### 2. Set Environment Variables

```bash
# Required — your OpenAI-compatible API key
export OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxx

# Required for third-party providers (auto-appends /v1)
export OPENAI_BASE_URL=https://yunwu.ai

# Optional — model names
export OPENAI_MODEL=gpt-4o                    # default: gpt-4o
export OPENAI_SMALL_FAST_MODEL=gpt-4o         # lighter model for verifier/reviser
export MAX_ATTEMPTS=10                        # default: 10
```

Any OpenAI-compatible provider works — OpenAI, DeepSeek, Together AI, yunwu.ai, local vLLM, etc. The framework auto-appends `/v1` to the base URL if missing.

### 3. Run

**Solve a problem from a file:**

```bash
uv run python run.py --problem problems/example_problem.txt
```

**Solve an inline problem:**

```bash
uv run python run.py --problem "Prove that the sum of the first n odd numbers equals n^2."
```

**Override model and max attempts:**

```bash
uv run python run.py \
  --problem "Find all integer solutions to x^2 + y^2 = z^2 with x,y,z < 100." \
  --model deepseek-chat \
  --max-attempts 5
```

**Verbose mode (debug logging):**

```bash
uv run python run.py --problem problems/example_problem.txt -v
```

### 4. Output

The solver prints progress to stdout:

```
======================================================================
  PHY-AGENT: Mathematical Problem Solver
======================================================================

Model: gpt-4o
Max attempts: 10

Problem:
Prove that sqrt(2) is irrational.
----------------------------------------------------------------------

[Orchestrator] Step 1: Calling Generator (attempt 1/10)...
  [generator] We proceed by contradiction. Assume sqrt(2) = p/q ...
    -> tool: write_file(file_path=..., content=...)

[Orchestrator] Step 2: Calling Verifier (attempt 1/10)...
  [verifier] {"status": "CORRECT", "feedback": "The proof is valid..."}

[Orchestrator] Verifier returned: CORRECT (attempt 1/10)
[Orchestrator] SOLVED! Final solution saved to /path/to/final_solution.txt

**Problem solved in 1 attempt(s)!**

======================================================================
  DONE
======================================================================
```

When the problem is solved, the solution is saved to `final_solution.txt` in the working directory.

## Alternative Interfaces

### ADK Web UI

```bash
adk web phy_agent
```

Opens an interactive web interface. Type your math problem as the first message.

### ADK CLI Chat

```bash
adk run phy_agent
```

Interactive terminal chat with the orchestrator.

## CLI Reference

```
usage: run.py [-h] --problem PROBLEM [--max-attempts N] [--model MODEL] [-v]

Arguments:
  --problem PROBLEM     Path to a .txt/.tex file, or an inline problem string
  --max-attempts N      Max verification loop iterations (default: 10)
  --model MODEL         Override OPENAI_MODEL env var (e.g. gpt-4o, deepseek-chat)
  -v, --verbose         Enable debug logging
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | API key for your LLM provider |
| `OPENAI_MODEL` | No | `gpt-4o` | Model name for the Generator agent |
| `OPENAI_BASE_URL` | No | OpenAI API | Base URL (auto-appends /v1) |
| `OPENAI_SMALL_FAST_MODEL` | No | `$OPENAI_MODEL` | Model for Verifier and Reviser agents |
| `MAX_ATTEMPTS` | No | `10` | Max Generate-Verify-Revise iterations |
| `GENERATOR_MODEL` | No | `$OPENAI_MODEL` | Override model for the Generator agent |

## Project Structure

```
Phy-Agent/
├── pyproject.toml                          # Dependencies & packaging
├── run.py                                  # CLI entry point
├── problems/
│   └── example_problem.txt                 # Sample problem
└── phy_agent/
    ├── __init__.py
    ├── agent.py                            # root_agent (ADK discovers this)
    ├── orchestrator.py                     # SolverOrchestrator (custom BaseAgent)
    ├── models.py                           # VerificationResult Pydantic model
    ├── prompt.py                           # Orchestrator prompt
    ├── tools/
    │   ├── __init__.py                     # Tool exports
    │   └── file_tools.py                   # read, write, edit, bash, ls
    └── sub_agents/
        ├── __init__.py
        ├── generator/
        │   ├── agent.py                    # Generator LlmAgent
        │   └── prompt.py                   # Generator system prompt
        ├── verifier/
        │   ├── agent.py                    # Verifier LlmAgent
        │   └── prompt.py                   # Verifier system prompt
        └── reviser/
            ├── agent.py                    # Reviser LlmAgent
            └── prompt.py                   # Reviser system prompt
```

## How It Works

1. **Problem Ingestion** — The problem text is loaded into `session.state["problem"]` from a file or inline string.

2. **Generation** — The Generator agent reads the problem, reasons step-by-step, and produces a candidate solution saved to `candidate_solution.txt` and `session.state["candidate_solution"]`.

3. **Verification** — The Verifier evaluates the solution using structured output (`output_schema=VerificationResult`) and returns one of:
   - `CORRECT` — solution is mathematically sound
   - `CRITICALLY_FLAWED` — fundamental approach is wrong, needs full regeneration
   - `MINOR_FIXES_NEEDED` — small errors fixable by the Reviser

4. **Branching** — The orchestrator routes based on the verdict:
   - **CORRECT**: saves `final_solution.txt` and terminates
   - **CRITICALLY_FLAWED**: sends feedback back to Generator for a new approach
   - **MINOR_FIXES_NEEDED**: sends feedback to Reviser for surgical corrections

5. **Iteration** — Steps 2-4 repeat until the solution is correct or `MAX_ATTEMPTS` is exhausted.

## Design Decisions

- **Custom `BaseAgent` orchestrator** for precise control over three-way branching (CORRECT / FLAWED / MINOR), which `LoopAgent` cannot express natively.
- **`output_schema`** on the Verifier forces structured JSON output via Pydantic, with fallback text parsing for robustness.
- **Shared session state** with `output_key` + `{state_key}` instruction templates for inter-agent data flow.
- **`LiteLlm`** wrapper enables swapping LLM providers without any code changes.
- **Separate sub-agent directories** following the [ADK samples](https://github.com/google/adk-samples) project convention.

## License

MIT
