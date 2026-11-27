---
name: banking-membership
description: Handle Rho Bank Plus membership questions about billing, research reports, advisor consultations, out-of-network ATM fee reimbursements, and margin lending.
---

# Rho Bank Plus membership

Use the [membership documents](references/documents.md) to choose between membership benefits and margin lending. Retrieve the specific article from the banking KB shell or permission-scoped SDK Read/Grep when available. Read current pricing, allowances, caps, rates, and product conditions from that article.

## Choose the workflow

- **Membership billing or benefits.** Explain the billing cadence and the applicable monthly inclusions. Research reports are accessed through the account. Advisor sessions are booked in the account after the customer checks their remaining included time. For enrolment, cancellation, or a billing adjustment, look for a documented procedure or route to Support under the base policy.
- **ATM reimbursement.** Confirm the request concerns an eligible out-of-network ATM operator fee on a Rho-Bank debit card. Check the current reimbursement cap in the membership article. The article directs the customer to keep the receipt until the fee appears and contact Support with transaction details if reimbursement does not post automatically. Distinguish operator fees from conversion and other third-party charges.
- **Margin lending.** Explain how the customer checks available capacity in the account and submits an advance request. Capacity depends on eligibility and collateral. Approval comes before disbursement and interest accrues on the disbursed outstanding balance. Use current documented rates for estimates and identify the statement as the source of actual charges. For repayment questions, use the margin guide and confirm the posted balance after repayment.

## Authority and confirmation

Handle general product questions from policy. If banking-tool access to private information is needed, use the base identity lookup to match two customer-provided verification fields, use `get_current_time`, and call `log_verification` before proceeding.

Use the shell or SDK reading tools for KB retrieval only. Keep dashboard actions with the customer unless the current KB explicitly assigns the action to a banking tool. For a documented discoverable agent operation, call `unlock_discoverable_agent_tool` before `call_discoverable_agent_tool` and follow the returned schema. Grant a documented customer tool with `give_discoverable_user_tool` before asking the customer to use it.

Follow the documented support route and base transfer policy when needed. Confirm a reimbursement, booking, margin advance, repayment, or transfer only from the corresponding account status or tool result.
