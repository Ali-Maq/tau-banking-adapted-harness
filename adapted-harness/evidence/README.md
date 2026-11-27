# τ-Banking run evidence

Every completed Harbor banking job from the session is in [harbor/](harbor/). The archive includes the passing and failing attempts, saved-trace replays, live runs, and Harbor native analysis jobs. [local/](local/) contains the Smoke and Dev runs from the standalone τ-Banking runner. The bundled [Dev baseline](../baseline/dev-sonnet55-terminal/traces/index.md) is in its original location.

## Run history

| Run | Native reward | Evidence |
|---|---:|---|
| Saved Smoke `072` and `014` replay | 1/2 | [Trials](harbor/tau-banking-saved-smoke-20261127-123609-308027/) |
| Live Claude Agent SDK pilot | 2/2 | [Trials](harbor/tau-banking-claude-sdk-smoke-20261127-124231-706302/) |
| Live OpenAI Agents SDK Smoke | 3/6 | [Trials and analysis](harbor/tau-banking-openai-agents-sdk-smoke-20261127-130106-102183/) |
| First full Harbor Dev run | 12/24 | [Trials and analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-134918-726368/) |
| Checklist rerun, after verifier replay | 4/12 | [Original live trials](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-141456-184861/) · [Regrade and analysis](harbor/tau-banking-dev-checklist-regrade-20261127-142143-706481/) |
| Eight remaining cases, first repair round | 3/8 | [Trials and analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/) |
| Five remaining cases, second repair round | 4/5 | [Trials and analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/) |
| Rewards fixture repair for `026` | 1/1 | [Trial and analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143826-940263/) |
| Tool dispatch follow-up for `066` | 1/1 | [Trial and analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-144311-239323/) |
| Full Harbor Dev rerun | 18/24 | [Grade comparison and failure calls](final-dev-2026-11-27.md) |
| Follow-up on six Dev failures | 6/6 | [Grades, calls, and native analysis](dev-six-repairs-2026-11-27.md) |
| Full Dev rerun after six repairs | 22/24 | [Grades, calls, and native analysis](dev-after-six-repairs-2026-11-27.md) |

## Passing attempts for the eight repairs

| Task | Grade basis | Tool calls and responses | Native analysis |
|---|---|---|---|
| `015` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_015__Ztb6WZy/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_015__Ztb6WZy/analysis.json) |
| `026` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143826-940263/task_026__9REZiCr/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143826-940263/task_026__9REZiCr/analysis.json) |
| `066` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-144311-239323/task_066__t4zk5NZ/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-144311-239323/task_066__t4zk5NZ/analysis.json) |
| `070` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_070__rPJRd6X/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_070__rPJRd6X/analysis.json) |
| `071` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_071__jeCtKYX/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_071__jeCtKYX/analysis.json) |
| `082` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_082__64Bv4Z7/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-142933-698549/task_082__64Bv4Z7/analysis.json) |
| `083` | Action | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_083__nEKFZBB/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_083__nEKFZBB/analysis.json) |
| `084` | DB | [Trajectory](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_084__eShEPK7/agent/trajectory.json) | [Report](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-143502-279829/task_084__eShEPK7/analysis.json) |

The `trajectory.json` pairs the submitted arguments and returned output by call ID. `extra.tau_role` identifies which role made the call. SDK trials also contain separate banking and customer traces and tool dictionaries, plus `tool-hooks.jsonl`. Read `verifier/tau-grade.json` for the benchmark reward. `analysis.json` comes from Harbor's native analysis, and `validation/` contains the analyzer trial results. Some earlier attempts produced a validation error, which remains part of the run history.

The first passing `066` trial still had a `Tool not found` error. After the dispatcher instructions were clarified, the new trial recorded 35 banking calls and one customer call. The verifier and all three native analysis checks passed.

This is a publication copy. It keeps simulated tool IDs, transaction data, statuses, and grades. Contact fields, local machine paths, credential-shaped values, provider payloads, and raw infrastructure logs are omitted or redacted. The frozen TEST trace bodies are kept out of this archive. See the [exporter](../harbor/export_evidence.py) for the file and field selection.
