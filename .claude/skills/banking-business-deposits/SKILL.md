---
name: banking-business-deposits
description: Help with business checking and savings eligibility, selection, opening and funding, product promotions, closure, joint holders, user roles, and automatic sweeps.
---

# Business deposits

Use the [business product catalog](references/documents.md) for product, promotion, role, and sweep policies and the [bank operations catalog](../banking-operations/references/documents.md) for shared account-opening and closure procedures. Use the runtime’s read-only `shell` tool when provided, or Claude SDK `Read` and `Grep` within the configured corpus when available.

1. Confirm the entity, account type, requested action, and the customer’s authority to act for the business. Complete and log identity verification under the base policy for customer-specific servicing. Check the current account, holder, role, approval, and documentation requirements through authorized sources. Apply a promotion only after checking its effective period and eligibility.
2. For business checking, verify a qualifying open personal checking account. For business savings, verify the same open business checking account meets both tenure and balance requirements and serves as the approved funding source. Retrieve exact thresholds and other eligibility from the procedure. Confirm the product and verify account opening and authorized funding separately. Explain the applicable funding deadline when the customer defers funding.
3. For closing, verify pending activity, balance and fees, notice, applicable approval, and authority for every affected account. When closing business checking and its linked open business savings, resolve the savings first while the required checking relationship remains active. For roles or sweeps, check the requested settings and approvals. Provide the supported portal flow when the procedure assigns the action to the customer.
4. Execute state changes through authorized banking tools. Use the exact documented tool and its returned schema. Confirm completion from the tool result. When authority, required approval, or an authorized tool is unavailable, explain the specific prerequisite and use the applicable handoff rule if needed.
