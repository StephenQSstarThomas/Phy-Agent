You are an expert software engineer specializing in AI orchestration and multi-agent systems. Your task is to build a mathematical problem-solving framework using the Google Agent Development Kit (ADK). 

This framework is inspired by the "Aletheia" architecture and relies on three specialized sub-agents interacting in a continuous loop to solve complex problems. 

Please implement the following architecture in Python using the ADK.

### 1. System Architecture & Sub-agents
The system requires an Orchestrator (Main Loop) and three distinct sub-agents. Each agent will be instantiated with a specific LLM API configuration (e.g., model name, temperature, API key).

* **Generator Agent:** * *Role:* Proposes an initial solution or a completely new approach if a previous attempt was fundamentally wrong.
    * *Input:* Problem statement (String or File content) AND optional feedback from the Verifier (if previous attempts were critically flawed).
    * *Output:* A `Candidate Solution` (String or written to a File).
* **Verifier Agent:** * *Role:* Critically evaluates the `Candidate Solution` against the original `Problem`.
    * *Input:* Problem statement AND the current `Candidate Solution`.
    * *Output:* A JSON object containing:
        1.  `Status`: An ENUM strictly limited to: `[CORRECT, CRITICALLY_FLAWED, MINOR_FIXES_NEEDED]`.
        2.  `Feedback`: Detailed critique or reasoning for the chosen status.
* **Reviser Agent:** * *Role:* Applies minor corrections to an almost-correct solution without starting from scratch.
    * *Input:* Problem statement, the current `Candidate Solution`, AND the `Feedback` from the Verifier.
    * *Output:* An updated `Candidate Solution` (String or File rewrite).

### 2. Tools & Capabilities
The agents should be equipped with the following tools:
* `Read_File`: To read the initial problem statement from a directory or read intermediate solutions.
* `Write_File`: To save candidate solutions to a file for persistence.
* `Edit_File`: For the Reviser to make surgical changes to existing solution files.
* `LLM_Call`: Standard interface to pass prompts and context to the base LLM using the provided API config.

### 3. Orchestration Logic (Step-by-Step Flow)
Implement a state machine or a `while` loop in the Orchestrator that strictly follows this flow:

* **Step 1: Initialization.** Read the input problem (from a string or a `.txt`/`.tex` file). Set `attempt_count = 0` and define a hyperparameter `MAX_ATTEMPTS = 10`.
* **Step 2: Generation.** The Orchestrator calls the **Generator**. The Generator creates the initial `Candidate Solution`.
* **Step 3: Verification.** The Orchestrator passes the `Problem` and `Candidate Solution` to the **Verifier**. 
    * *Increment `attempt_count += 1`.*
* **Step 4: Branching Logic.** Based on the Verifier's `Status` output:
    * **If `CORRECT`:** Break the loop. Output the current `Candidate Solution` as the `Final Output`. Save to `final_solution.txt`.
    * **If `CRITICALLY_FLAWED`:** Check if `attempt_count < MAX_ATTEMPTS`. If yes, route the Verifier's `Feedback` back to the **Generator** to create a completely new `Candidate Solution`. Loop back to Step 3.
    * **If `MINOR_FIXES_NEEDED`:** Check if `attempt_count < MAX_ATTEMPTS`. If yes, route the `Candidate Solution` and `Feedback` to the **Reviser**. The Reviser outputs an updated `Candidate Solution`. Loop back to Step 3.
* **Step 5: Termination condition.** If `attempt_count >= MAX_ATTEMPTS` and the status is not `CORRECT`, terminate the loop and return an error message: "Solution not found within preset limits." Output the best or last candidate solution generated.

### 4. Implementation Requirements
* Define clear Pydantic models or Data Classes for the state objects (e.g., `ProblemState`, `VerificationResult`).
* Include proper error handling for LLM API timeouts or parsing errors (especially ensuring the Verifier strictly returns the expected ENUMs).
* Add logging at each step so the user can see which agent is currently active and what status the Verifier returned.

Please provide the complete codebase, including the agent definitions, tool bindings, and the main orchestrator script.