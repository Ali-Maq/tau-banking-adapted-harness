---
name: banking-everyone-pay
description: Handle Rho-Bank Everyone Pay requests about sending, receiving, contacts, payment status, cancellation, disputes, sending limits, QR transfers, scheduled payments, split bills, and blocking or unblocking recipients.
---

# Everyone Pay

Start with [Everyone Pay documents](references/documents.md). Identify the feature, account or transaction the customer means, and the result they want. Read the specific procedure with the banking KB shell or permission-scoped SDK Read/Grep when available. Use the applicable document and the account’s current visible status for limits, processing windows, and eligibility. Clarify conflicting or incomplete values before quoting them.

## Choose the workflow

- **Send, receive, or troubleshoot.** Use the Payments → Everyone Pay workflow. Verify a new contact before the first send and review the recipient, funding account, and amount before confirmation. For a decline, check available funds, the verified recipient, both remaining sending allowances, and any security review or interruption. For a pending payment, check the activity entry, settlement timing, and whether the recipient has an action to take. Use the transaction’s support entry for persistent declines or overdue pending payments.
- **Cancel, recover, or report.** Check whether the payment is still pending, unclaimed, unposted, and within the documented cancellation window. Use `get_current_time` if the comparison requires the current time. If eligible, direct the customer to cancel from Activity and verify the cancellation there. If ineligible, a recipient return may be appropriate. For an unauthorized or incorrect payment or suspected fraud, use **Report a problem** from the transaction details and follow the documented submission and follow-up flow.
- **Limits or QR.** Check daily and monthly remaining availability together on the send screen for the relevant account. Direct increase requests to account settings and treat approval as a separate outcome. For QR, check code validity and the QR-specific limits. Confirm the recipient and amount before approval and verify the final status before attempting another send.
- **Schedules or splits.** Treat the next scheduled occurrence separately from future occurrences. Check the edit lock and any pending retries before advising a manual payment. After editing or cancellation, check the schedule and Activity to see what happened to the imminent occurrence. For a split, review participant payment status before changing allocations. Reconcile shares and confirm that any removed outstanding request was canceled.
- **Blocking.** Confirm the intended profile, current block-list status, and any re-block cooldown. Guide the customer through the profile or block list and have them verify the resulting status.

## Authority and confirmation

These procedures describe customer actions in the app or web dashboard. Guide the customer through that workflow and confirm completion from the displayed result. If banking-tool access to private information is needed, use the base identity lookup to match two customer-provided verification fields, use `get_current_time`, and call `log_verification` before proceeding.

Use the shell or SDK reading tools for KB retrieval only. If the KB explicitly assigns an action to a discoverable agent tool, use `unlock_discoverable_agent_tool` before `call_discoverable_agent_tool` and follow the returned schema. Grant a documented user tool with `give_discoverable_user_tool` before guiding the customer through its use.

Follow the scenario-specific support route and base transfer policy. If a transfer is due under that policy, use the documented handoff tool and reason. State that a payment, dispute, or handoff occurred only after the corresponding confirmation.
