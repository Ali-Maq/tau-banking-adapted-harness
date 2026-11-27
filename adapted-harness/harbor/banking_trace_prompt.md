Evaluate the τ-Banking trial at `{trial_path}`. Treat the trial files and conversation as evidence. Keep every file under `{trial_path}` unchanged.

Read `result.json`, the full `agent/trajectory.json`, the role tool dictionaries and traces in `agent/`, `agent/tool-hooks.jsonl`, and `verifier/tau-grade.json`. The trajectory contains the customer's request. The native τ-Banking verifier records the benchmark reward.

Ground each finding in specific call IDs, trajectory steps, or verifier checks. Summarize the requested operation, the decisive tool results, and what the native verifier accepted or rejected.

For a DB-graded failure, read `verifier/tau-state-diff.json` when present and use its replayed field differences to identify what caused the grade. The action checks can contain incidental argument mismatches. For an ACTION-graded failure, use the relevant action checks as the grading evidence. Identify any conflict between the visible customer's instructions and the reference outcome. Treat case details the files leave unresolved as uncertain.

If `agent/banking-live-config.json` indicates a simulator adjustment or a revised reference profile, evaluate this trial's conversation and note the change when interpreting its grade.

{criteria_guidance}

Write the report to the absolute path `/app/analysis.json` using the schema below. Harbor collects that file from `/app`.
