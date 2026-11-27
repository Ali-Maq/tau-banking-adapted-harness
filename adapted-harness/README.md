# τ-Banking in Harbor

The exercise in [PACK.md](PACK.md) asks whether an agent can find the right banking policy, apply it in conversation, and make the expected change in a simulated database. This branch adds a Harbor runner and verifier, then uses the recorded failures to revise the agent's instructions and a small set of Dev fixtures.

## Results

| Run | Passed | What it measured |
|---|---:|---|
| Saved Dev baseline | 11/24 | Sonnet 5.5 in both roles with the original terminal retrieval policy |
| First full Harbor Dev run | 12/24 | OpenAI Agents SDK with Sonnet 5.5 and the handoff preflight policy |
| First targeted Harbor rerun | 4/12 | Rerun of the 12 failures, with a separate verifier replay to recover one grading error |
| Remaining eight Dev cases | 8/8 | Latest passing attempts across three targeted jobs after scenario, prompt, and reference corrections |
| Tool dispatch follow-up for `066` | 1/1 | 36 calls with no tool errors. The native role and tool trace audit passed. |
| [Full Harbor Dev rerun](evidence/final-dev-2026-11-27.md) | 18/24 | Final configuration with one attempt per task |
| [Follow-up on six Dev failures](evidence/dev-six-repairs-2026-11-27.md) | 6/6 | Five passed in the six-task rerun and `082` passed after a separate scenario correction |
| [Full Dev rerun after six repairs](evidence/dev-after-six-repairs-2026-11-27.md) | 22/24 | One attempt per task on the repaired harness |

The 8/8 is a repair check on cases selected from observed failures. It combines attempts from three revisions. The 18/24 full run preceded the six targeted repairs. The saved baseline uses the original fixtures. The historical frozen TEST run scored 20/37 on an earlier configuration.

The [evidence index](evidence/README.md) links the run results, full banking and customer tool traces, verifier checks, and Harbor native analysis. Use it to see the calls and returned values behind a grade.

## Design decisions

- **τ-Banking owns the simulation.** The orchestrator advances the conversation, dispatches tools, and returns each result to the caller. Both roles have separate tool dictionaries. The OpenAI Agents SDK supplies Sonnet 5.5 turns for those roles. An earlier two-case Harbor run used the Claude Agent SDK for the banking role and the native τ-Banking customer.
- **Tool execution stays in the environment.** The banking role reads the knowledge base through the existing read-only shell and uses the registry to unlock and call discoverable tools. The customer uses its own tools for actions such as submitting a cash-back dispute. Hooks record the caller, call ID, execution status, and latency. The ATIF trajectory pairs each request with its tool result.
- **Harbor runs the native grader.** The verifier replays the trusted trace and applies the task's own reward basis. A DB task checks final state. An Action task checks the required calls. Harbor's native analysis runs separately and explains the trace, including recovered errors that can coexist with a passing benchmark grade.
- **Changes came from failed traces.** The prompt checks whether a handoff is allowed before choosing a reason, checks product eligibility before opening an account, and calls for per-transaction dispute checks before writing. The Dev simulator clarifications supply missing customer facts only to the simulator. The Dev verifier applies explicit reference overrides when the live trace declares that profile.

### What changed in the eight cases

| Case | Change |
|---|---|
| `015` | Give the customer the documented referral-link tool once the offer terms match. |
| `026` | Audit both cards for over-credits and under-credits. Align nine ordinary starting rewards and the $149.99 Zoom reference with the published round-down rule. The final run resolved four disputes and wrote 1,020, 6,300, 3,800, and 1,499 points. |
| `066` | Compare annual yield after allocating money for the checking fee waiver. Use the account class required by the opening procedure. The role audit caught an invented tool name, which prompted the explicit unlock-and-dispatch instructions. |
| `070`, `071` | Give the simulator a business formation date to disclose when asked. Pass `Sky Blue` as the account class and specify business checking in the separate type field. |
| `082` | Distinguish an observed PIN from a voluntarily shared PIN. Record the customer's FitLife provisional-credit choice and the authorized card closures. |
| `083` | Use the $425 actually disputed, include the required liability field, and check the separate Green card freeze. Compare decoded arguments with the expected values. |
| `084` | Establish statement dates, choose the earlier duplicate, and respect the per-account open-dispute limit. |

## Run it locally

Use Python 3.12 or 3.13, `uv`, Node.js, and Docker for Harbor. The published runs used Harbor 0.25.0. From the repository root, install the project and create the isolated model-adapter environment.

```sh
uv sync
npm install -g @anthropic-ai/sandbox-runtime@0.0.23
uv venv --python 3.12 .venv-openai-agents
uv pip install --python .venv-openai-agents/bin/python 'openai-agents[litellm]==0.26.0'
```

Set `ANTHROPIC_API_KEY` in your environment or the repository's ignored `.env`. Put your Harbor executable on `PATH` or set `HARBOR_BIN` to its path.

```sh
# Replay and grade two published baseline traces without model calls.
.venv/bin/python adapted-harness/harbor/run_replay.py \
  adapted-harness/baseline/dev-sonnet55-terminal/results.json task_072 task_014

# Run one live Dev task with Sonnet 5.5 in both roles.
.venv/bin/python adapted-harness/harbor/run_replay.py \
  --split dev --live --handoff-preflight --n-concurrent 1 \
  --openai-agents-python .venv-openai-agents/bin/python \
  adapted-harness/baseline/dev-sonnet55-terminal/results.json task_066

harbor view data/simulations/harbor-replay/jobs --jobs
```

For a fresh native analysis, point `JOB_PATH` at the printed Harbor job directory. Export `ANTHROPIC_API_KEY` to the shell for this command. Generate DB diffs first so the analyst can read them for cases that failed the DB check.

```sh
.venv/bin/python adapted-harness/harbor/state_diff.py \
  adapted-harness/baseline/dev-sonnet55-terminal/results.json "$JOB_PATH"
harbor analyze "$JOB_PATH" --model claude-sonnet-5-5 \
  --rubric adapted-harness/harbor/banking_trace_rubric.toml \
  --prompt adapted-harness/harbor/banking_trace_prompt.md --ek auto_mounting=true
```

The original runner remains available as `adapted-harness/run.sh smoke my-smoke`. Its output goes to `data/simulations/my-smoke/results.json`. Run `adapted-harness/export_traces.sh data/simulations/my-smoke` for Markdown traces. The [saved Dev baseline](baseline/dev-sonnet55-terminal/traces/index.md) used code at `19f13ea3`, Sonnet 5.5 in both roles with empty model arguments, one trial per task, and `terminal_use`. The [split lists](splits/) define six Smoke, 24 Dev, and 37 TEST tasks.

If you use Langfuse, set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY` for your own project. Run `uv run --no-sync python -m tau2.runner.banking_langfuse --check` and set `TAU2_LANGFUSE_ENABLED=1` on the original runner to export the completed batch.

## Design notes

- [Harbor architecture and sequence](../docs/system-design/proposed-harbor-system-design.md)
- [Original orchestrator](../docs/system-design/original-system-orchestrator-design.md), [Smoke sequence](../docs/system-design/original-smoke-orchestrator-sequence.md), and [the recorded `072` sequence](../docs/system-design/original-smoke-task-072-sequence.md)
- [Native grader review](../docs/system-design/native-grader-review.md) and [prompt and evaluator state transitions](../docs/system-design/prompt-evaluator-state-transitions.md)
- [Claude skills and policy files](../docs/system-design/claude-banking-skills.md) and [knowledge graph](../docs/system-design/knowledge-graph/README.md)

For a live banking system, the first controls would be server-side authorization for each write, a record of customer consent, and a post-write read for any action that can affect balances, cards, or account access. The benchmark's final-state match cannot show whether those controls ran at the right time. The ordered trace gives reviewers something to check.
