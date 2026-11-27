# Original Grader Design

The original τ-Banking SMOKE run scored each completed trajectory using the benchmark's deterministic database and action checks.

```mermaid
flowchart TD
    Trace["Completed trajectory"] --> Stop{"Agent or customer stop?"}
    Stop -->|"No"| Zero["Assign reward 0"]
    Stop -->|"Yes"| Actual["Replay recorded state-changing calls from the task's initial state"]
    Criteria["Grader-only task criteria"] --> Expected["Replay reference actions from the same initial state"]
    Actual --> DB["Compare final agent and customer database hashes"]
    Expected --> DB
    Stop -->|"Yes"| Actions["Match recorded tool calls against required actions"]
    Criteria --> Actions
    DB --> Reward["Compute reward using the task's reward_basis"]
    Actions --> Reward
    Criteria --> Reward
    Reward --> Results["Save reward and check details in results.json"]
    Zero --> Results
```

For normally ended SMOKE cases, the evaluator records both checks. The task's `reward_basis` determines which check contributes to the score. In the original SMOKE run, `task_014` used `ACTION` and the other five tasks used `DB`. The action check matches required tool names and arguments against the recorded calls. The reference actions and database comparisons stay in the grader. A separate Sonnet review can annotate saved conversations without changing the benchmark reward.

[Reward calculation](../../src/tau2/evaluator/evaluator.py#L202) · [Database replay](../../src/tau2/evaluator/evaluator_env.py#L85) · [Action matching](../../src/tau2/evaluator/evaluator_action.py#L16) · [Original orchestrator design](original-system-orchestrator-design.md)
