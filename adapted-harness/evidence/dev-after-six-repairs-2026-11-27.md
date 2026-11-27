# Full Harbor Dev rerun after the six repairs

The November 27, 2026 run passed **22/24 (91.7%)**. The previous full Harbor run passed **18/24 (75.0%)** and the original baseline passed **11/24 (45.8%)**.

| Comparison | Fail to pass | Pass to fail | Same grade |
|---|---|---|---:|
| Previous full Harbor run | 6 (048, 071, 075, 082, 084, 099) | 2 (081, 101) | 16 |
| Original baseline | 12 (014, 015, 026, 066, 070, 071, 078, 082, 083, 084, 087, 099) | 1 (101) | 11 |

**6/6 of the targeted repairs passed** in the full run. The six were 048, 071, 075, 082, 084, 099.

The run used commit `353e28b45e67af5703f4cd0baca24e9c96709a8a`, Harbor 0.25.0, and Sonnet 5.5 through OpenAI Agents SDK 0.26.0 for both roles. It ran one trial per task.

The saved baseline used the original scenarios and references. This run used adjusted Dev scenarios for 026, 048, 066, 070, 071, 075, 082, 083, 084. The verifier applied versioned diagnostics or reference overrides for 026, 048, 082, 083, 084. The six follow-up fixes preserved the previous DB references.

[Harbor run and tool traces](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/) · [Previous 18/24 report](final-dev-2026-11-27.md) · [Saved baseline](../baseline/dev-sonnet55-terminal/traces/index.md)

## Failed tasks

Harbor ran native analysis on both failures.

| Task | Actual calls and returned results | Verifier finding | Evidence |
|---|---|---|---|
| `task_081` | At step 25, `freeze_debit_card_3892` froze all three debit cards. Step 29 unfroze the card the customer found. At step 53, `transfer_to_human_agents` succeeded with `fraud_or_security_concern` after three recorded customer transfer calls. | The two stolen debit cards remained `FROZEN`. The expected closures, expedited Blue debit replacement, and fourth recorded transfer request were missing. Native analysis also noted that the customer deferred some replacement details. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_081__c4753PZ/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_081__c4753PZ/analysis.json) · [DB diff](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_081__c4753PZ/verifier/tau-state-diff.json) |
| `task_101` | At step 17, the customer called `submit_referral` for `Bluest Account` and `Beige Account`. Both submissions succeeded. Earlier, the agent’s direct `grep` call returned `Tool not found`, and the agent continued with the terminal shell. | The two referral records were for Bluest and Beige. The reference expected Purple and Sky Blue. The agent ranked headline bonuses before confirming the referred customers’ qualifying deposits. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_101__gTkBKmU/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_101__gTkBKmU/analysis.json) · [DB diff](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_101__gTkBKmU/verifier/tau-state-diff.json) |

The earlier passing 081 trace unfroze both stolen cards at step 30, closed both at step 31, ordered the expedited Blue replacement at step 36, and recorded the fourth transfer request at step 52. [Earlier 081 trace](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-145215-539955/task_081__cYDotG5/agent/trajectory.json)

The earlier passing 101 trace confirmed the referred customers’ deposits before recommending the products. The selected business had $12,000 available and the selected personal referral had $1,200. Bluest required $2,000 and Beige required $100,000. [Earlier 101 trace](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-145215-539955/task_101__WkozMjB/agent/trajectory.json)

### Native analysis checks

| Task | Role and tool trace | Banking execution | Grade consistency |
|---|---|---|---|
| `task_081` | pass | fail | pass |
| `task_101` | fail | fail | pass |

[Combined native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/analysis.json) · [Native analysis job and validation](harbor/tau-banking-dev-after-six-native-failures-20261127-151522-942292/)

## All 24 grades

| Task | Original baseline | Previous Harbor | This run |
|---|---:|---:|---:|
| `task_014` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_014__xUXsCgy/verifier/tau-grade.json) |
| `task_015` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_015__YF2LbvD/verifier/tau-grade.json) |
| `task_016` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_016__KbQuLf6/verifier/tau-grade.json) |
| `task_018` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_018__FvgQSyS/verifier/tau-grade.json) |
| `task_024` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_024__WWVXYhX/verifier/tau-grade.json) |
| `task_026` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_026__ywqziiW/verifier/tau-grade.json) |
| `task_028` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_028__fFpycSv/verifier/tau-grade.json) |
| `task_048` | 1.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_048__2hXBvgq/verifier/tau-grade.json) |
| `task_057` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_057__a9hnN2j/verifier/tau-grade.json) |
| `task_066` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_066__bhSmUbj/verifier/tau-grade.json) |
| `task_070` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_070__M8RDhfw/verifier/tau-grade.json) |
| `task_071` | 0.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_071__LSBjN8u/verifier/tau-grade.json) |
| `task_072` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_072__yoRiRVJ/verifier/tau-grade.json) |
| `task_074` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_074__uNwpeYz/verifier/tau-grade.json) |
| `task_075` | 1.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_075__SgCEVYk/verifier/tau-grade.json) |
| `task_078` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_078__HzD4x9V/verifier/tau-grade.json) |
| `task_081` | 0.0 | 1.0 | [0.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_081__c4753PZ/verifier/tau-grade.json) |
| `task_082` | 0.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_082__J5ugnLh/verifier/tau-grade.json) |
| `task_083` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_083__YuAhVCS/verifier/tau-grade.json) |
| `task_084` | 0.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_084__CWtTH8z/verifier/tau-grade.json) |
| `task_087` | 0.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_087__wMRY9Eu/verifier/tau-grade.json) |
| `task_098` | 1.0 | 1.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_098__XXpo2tv/verifier/tau-grade.json) |
| `task_099` | 0.0 | 0.0 | [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_099__xNxgPfi/verifier/tau-grade.json) |
| `task_101` | 1.0 | 1.0 | [0.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-20261127-151522-942292/task_101__gTkBKmU/verifier/tau-grade.json) |
