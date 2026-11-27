---
name: banking-bnpl
description: Handle Rho-Bank Buy Now, Pay Later questions about Bronze, Silver, Gold, Platinum, or Diamond plan eligibility, activation, checkout, installments, fees, early payoff, purchase protection, disputes, and dashboard balances or rewards.
---

# Buy Now, Pay Later

Open the [BNPL documents](references/documents.md). Identify the exact tier, whether the customer is applying or managing an existing plan, and the relevant purchase, account, or installment. Use the banking KB shell or permission-scoped SDK Read/Grep when available to read the tier’s procedure and terms. Source precise amounts, dates, rates, caps, and flags from the applicable document and the customer’s current offer, agreement, or dashboard. Treat unresolved placeholders as unavailable.

## Choose the workflow

- **Bronze or Silver.** Check eligibility and configuration before guiding activation in account settings. For Silver, follow the documented soft-credit-check disclosure when required. Check whether the feature is active, then have the customer look for the option on an eligible checkout screen before submitting a purchase.
- **Gold, Platinum, or Diamond.** Use the tier’s own application or activation procedure. For Gold, the customer applies from their account and accepts the agreement after approval. For Platinum, confirm the account’s eligibility and financing activation indicator after the customer reviews and accepts the terms. For Diamond, check the applicable segment, spend and, for enterprise applicants, revenue criteria. The customer submits the application and any evidence requested by that flow, reviews the terms, and checks approval and the installment schedule.
- **Existing plan.** Use the dashboard to distinguish active from closed plans, check principal and due or overdue installments, and review date and status filters. Check payment posting and remaining minimum due before advising another payment or auto-debit change. For early payoff, read the tier’s prepayment and penalty rules, verify the outstanding balance, and check closure after posting. Early-payment reward eligibility depends on the rules at posting and the installment cutoff. Treat the dashboard’s projection as an estimate.
- **Protection or dispute.** Check the relevant tier’s coverage, eligibility window, and documented submission route. Use Diamond concierge dispute support when enabled and standard support otherwise. Report only the recorded acknowledgement, case status, or decision.

## Authority and confirmation

Guide customer-side settings changes, applications, disclosures, purchases, and payments through the documented account workflow. Use only explicitly authorized banking tools for agent-side actions. If private account access is needed, use the base identity lookup to match two customer-provided verification fields, use `get_current_time`, and call `log_verification` before proceeding.

Use the shell or SDK reading tools for KB retrieval only. For an applicable discoverable agent operation, call `unlock_discoverable_agent_tool` before `call_discoverable_agent_tool` and follow the returned schema. Grant a documented customer tool with `give_discoverable_user_tool` before asking the customer to execute it.

Apply the scenario-specific support route and base transfer policy when the account workflow does not resolve the issue. Confirm approvals, activation, payments, rewards, or transfers from the corresponding observed status or tool result.
