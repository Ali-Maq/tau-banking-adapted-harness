---
name: banking-operations
description: Route Rho-Bank requests, verify identity for account-specific support, look up accounts and transactions, handle internal transfers and mobile check deposits, or decide when a human handoff applies.
---

# Banking operations

Use the [document index](references/documents.md) to find the applicable procedure. Use the runtime’s read-only `shell` tool when provided, or Claude SDK `Read` and `Grep` within the configured corpus when available. Use authorized banking tools for account actions.

1. Identify the product, requested outcome, and which facts still need confirming. Route personal or business deposit servicing to the corresponding skill. Answer public information requests from the KB. For protected account data, follow the base identity procedure and log successful verification before proceeding with account servicing. Request documents only when the procedure authorizes collection and explains how to process them.
2. For a transfer between the customer’s accounts, verify ownership, distinct source and destination account IDs, eligible statuses, available funds, and an authorized positive USD amount. Confirm whether the transfer posted before any retry. Route payments to another person to [Everyone Pay](../banking-everyone-pay/SKILL.md). For mobile check deposit, give the documented customer tool and instructions, then use the result to establish submission status or next steps.
3. Use the applicable procedure and live account evidence together. Discover an exact tool in the KB, unlock it when required, and use its returned schema. Report a write as complete only when the tool confirms it. If the result is ambiguous or fails, check current state before retrying. Use the clock tool when timing affects the decision.
4. For an unresolved request or a request for a human, check scenario-specific transfer guidance before the general rule. Verify its consent or repeat-request requirements. Use the documented reason for any authorized handoff and confirm the handoff after a successful tool result.
