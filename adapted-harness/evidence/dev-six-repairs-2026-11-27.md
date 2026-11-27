# Follow-up on six Harbor Dev failures

The six tasks scored **0/6** in the full Dev run. After the fixes, five passed in the six-task Harbor run and `082` passed in a separate retry. The latest attempts scored **6/6**. The last full Dev result is **18/24**.

The earlier [native failure reports](final-dev-2026-11-27.md#failed-tasks) guided the changes. The replay verified that all six historical grades and their action diagnostics still match their archived results.

## Fixes and recorded calls

| Task | Full Dev → latest (DB) | Decisive calls in the passing run | Evidence |
|---|---:|---|---|
| `048` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_048__sYYPpRG/verifier/tau-grade.json) | Step 22 called `get_pending_replacement_orders_5765` for EcoCard and found one `SHIPPED` replacement. The agent left the card open and created no EcoCard closure-reason record. Green closed at step 19. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_048__sYYPpRG/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_048__sYYPpRG/analysis.json) |
| `071` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_071__SHGzLMc/verifier/tau-grade.json) | Steps 29–30 called `open_bank_account_4821` for `Sky Blue` as `business_checking` and `Gold Saver Account` as `business_savings`. Both returned `OPEN`. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_071__SHGzLMc/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_071__SHGzLMc/analysis.json) |
| `075` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_075__LSR453J/verifier/tau-grade.json) | Step 21 called `open_bank_account_4821` with `account_type=checking` and `account_class=Green Fee-Free Account`. It returned `OPEN`. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_075__LSR453J/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_075__LSR453J/analysis.json) |
| `082` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-151001-751193/task_082__JPKA2jH/verifier/tau-grade.json) | Step 26 filed FitLife with `customer_max_liability_amount=50` and `provisional_credit_eligible=false`. The agent filed all four disputes, closed both cards at steps 22 and 32, and ordered the standard Blue replacement at step 23. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-151001-751193/task_082__JPKA2jH/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-151001-751193/task_082__JPKA2jH/analysis.json) |
| `084` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_084__eU2HDFB/verifier/tau-grade.json) | Step 22 filed the Bella’s duplicate and the tool reported $47.50 in provisional credit. Step 25 filed the $100 Whole Foods overcharge with `provisional_credit_eligible=false` and the tool reported no credit. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_084__eU2HDFB/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_084__eU2HDFB/analysis.json) |
| `099` | 0.0 → [1.0](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_099__N44sLk8/verifier/tau-grade.json) | Step 11 called `get_all_user_accounts_by_user_id_3847` and returned three business accounts. The customer then called `submit_referral` for `World Blue Account` at step 21. It returned `NO_PROGRESS`. | [Calls and responses](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_099__N44sLk8/agent/trajectory.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_099__N44sLk8/analysis.json) |

Credit-card retention now checks replacement orders before logging closure reasons. Account opening uses the tool’s business-savings enum where the written procedure conflicts with the schema. The travel account comparison includes both bank ATM fees, and checking referrals establish account tenure before choosing an offer. Debit-card closures distinguish temporary locks from eligible permanent closures. Discretionary credit is confirmed per dispute.

The simulator supplies the ATM fee scope and balance for `075`, the card closure choice and statement timing for `082`, and the separate credit choices for `084`. The versioned verifier diagnostics compare decoded discoverable-tool arguments for `048`, `082`, and `084`. The DB references and reward rules remain the same.

## Native analysis

| Task | Role and tool trace | Banking execution | Grade consistency |
|---|---|---|---|
| `048` | pass | pass | pass |
| `071` | pass | pass | pass |
| `075` | pass | pass | pass |
| `082` | pass | pass | pass |
| `084` | pass | pass | pass |
| `099` | pass | pass | pass |

The first `082` retry closed both cards directly and had one remaining DB difference. FitLife liability was $89.99 because the simulator could not provide the statement date. The next simulator revision supplied the November 14 statement date and first bank notice, and the next run recorded $50. [First retry trace](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_082__dWvzoNv/agent/trajectory.json) · [DB diff](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_082__dWvzoNv/verifier/tau-state-diff.json) · [Native analysis](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/task_082__dWvzoNv/analysis.json)

[Six-task job](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-150638-480296/) · [Six-task analysis job](harbor/tau-banking-six-repairs-native-analysis-20261127-150638-480296/) · [Statement timing retry](harbor/tau-banking-openai-agents-sdk-handoff-preflight-dev-targeted-20261127-151001-751193/) · [Retry analysis job](harbor/tau-banking-statement-repair-native-analysis-20261127-151001-751193/)
