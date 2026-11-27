# Original System Orchestrator Design

This diagram captures the τ-Banking text baseline at `084d883`, as described in [PACK.md](../../adapted-harness/PACK.md). The runner uses `terminal_use` with Sonnet 5.5 for both participants.

```mermaid
flowchart TD
    Start["run.sh selects a task split"] --> Loop["Python Orchestrator"]
    Loop -->|"Customer turn"| Customer["Sonnet 5.5 simulated customer"]
    Customer -->|"Message or tool call"| Loop
    Loop -->|"Banking agent turn"| Agent["Sonnet 5.5 banking agent"]
    Agent -->|"Message or tool call"| Loop
    Loop -->|"Execute call"| Env["Local tools: read-only KB shell and simulated banking DB"]
    Env -->|"Return result to caller"| Loop
    Loop -->|"Conversation ends"| Grade["Evaluate trace and final database state"]
```

The orchestrator runs one task at a time per simulation and routes model responses and tool results. The banking agent receives the public banking policy and its visible conversation history. The simulated customer receives its own scenario instructions. Both send model requests through LiteLLM. Tools execute locally in Python.

[Launcher](../../adapted-harness/run.sh#L17) · [Orchestrator source](../../src/tau2/orchestrator/orchestrator.py) · [Original grader design](original-grader-design.md)
