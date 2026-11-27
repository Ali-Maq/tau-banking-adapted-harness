# τ-Banking Prompt and Evaluator State Transitions

The text runner builds the banking environment with the selected retrieval variant. For `terminal_use`, `standard_prompt` expands the policy components from disk. The shell toolkit separately puts the knowledge base into a read-only sandbox. The agent discovers documents during its turn. The simulator receives its own customer scenario. [Prompt builder](../../src/tau2/domains/banking_knowledge/retrieval.py#L323) · [Environment factory](../../src/tau2/domains/banking_knowledge/environment.py#L36)

```mermaid
stateDiagram-v2
    state "Bind task and retrieval variant" as Bind
    state "Render policy and build runtime tools" as Build
    state "Initialize DB and role histories" as Init
    state "Customer turn" as Customer
    state "Banking agent turn" as Agent
    state "Execute pending tool calls in order" as Tools
    state "Finalize canonical trajectory" as Finalize
    state "Rebuild fresh evaluator environments" as Replay
    state "Combine checks by reward basis" as Reward
    state "Save trajectory and reward" as Persist
    state Route <<choice>>
    state Stop <<choice>>
    state Grade <<choice>>

    [*] --> Bind
    Bind --> Build
    Build --> Init
    Init --> Route
    Route --> Customer: Customer is next
    Route --> Agent: Agent is next
    Route --> Tools: Tool batch is pending
    Customer --> Stop: Append text, tool call, or stop
    Agent --> Stop: Append text, tool call, or stop
    Tools --> Stop: Append responses and route back to the caller
    Stop --> Route: Continue or finish pending tools
    Stop --> Finalize: Stop or limit reached
    Finalize --> Grade
    Grade --> Replay: Normal stop with criteria
    Grade --> Persist: Early reward for abnormal stop or absent criteria
    Replay --> Reward: Replay trace and reference actions, match required calls
    Reward --> Persist
    Persist --> [*]
```

## Replay dependencies

Online evaluation receives the bound retrieval variant, selected task, and required-read allowlist. Offline `evaluate-trajs` previously restored the allowlist alone. The banking environment then fell back to `alltools`, which could invoke an embeddings provider. Offline replay now restores the recorded retrieval variant and overrides together with the selected task. The reward calculation stays the same. [Online evaluator caller](../../src/tau2/runner/simulation.py) · [Offline evaluator settings](../../src/tau2/scripts/evaluate_trajectories.py#L138) · [Native reward](../../src/tau2/evaluator/evaluator.py#L202)

The prompt audit found a separate dependency. The agent-visible `list_discoverable_agent_tools` reads a log whose entries for read-only tools depend on the evaluator-derived allowlist. Two environments with different grading criteria can return different listings after the same tool invocation. Keep a separate caller-visible history when addressing this dependency. [Tool bookkeeping and listing](../../src/tau2/domains/banking_knowledge/tools.py#L686)

## Live state capture

Set `TAU2_BANKING_STATE_TRACE_DIR` to emit one JSONL file per text trial. It records the bound policy hash, role routing, history lengths, persisted transfer-request counts, tool call IDs and statuses, and aggregate grade. It records each event while the simulation is running, outside the agent context. Routing steps count transitions through the orchestrator. A single routing step can emit several trajectory messages. [State recorder](../../src/tau2/orchestrator/state_trace.py)

### Observed on live SMOKE `task_081`

| Routing step | Observation |
| --- | --- |
| 1 and 9 | The customer tool persisted the first and second transfer requests. |
| 52 | Two debit card closure calls returned error text. Both had `execution_status=executed` and `tool_error=false`. |
| 87 | The customer tool persisted the third transfer request. |
| 90 | The agent executed the handoff with three requests recorded. |
| 93 | The customer stopped. The evaluator recorded `DB=false`, reward `0`, and 35/37 action checks. |

The offline replay reproduced the live grade. Two database tables differed from the reference. The run had three transfer records where the reference had four and nine discoverable tool records where the reference had ten. The trace skipped the required dispute-history read and the agent-visible tool listing described above. [Live state log](../../adapted-harness/evidence/local/sdk-sonnet55-state-081-20261127/task_081/state.jsonl) · [Saved trace and grade](../../adapted-harness/evidence/local/sdk-sonnet55-state-081-20261127/task_081/tau-trace.json)
