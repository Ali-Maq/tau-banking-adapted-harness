---
name: banking-personal-deposits
description: Help with personal checking and savings products, eligibility, opening and funding, fees, interest and linked benefits, direct deposit inquiries, account closure, and deposit-account referrals.
---

# Personal deposits

Use the [product catalog](references/documents.md) for current terms and the [bank operations catalog](../banking-operations/references/documents.md) for shared account-opening, closure, referral, and linked-rate procedures. Use the runtime’s read-only `shell` tool when provided, or Claude SDK `Read` and `Grep` within the configured corpus when available.

1. Confirm checking or savings, the product tier, and the requested outcome. For customer-specific servicing, complete and log identity verification under the base policy. Use authorized read tools to check ownership and relevant account status, balances, pending activity, and dates. Ground interest, benefits, promotions, and deadlines in the applicable product and program documents.
2. For opening, verify the specific eligibility rules, including any qualifying linked account, and confirm the exact product selection. Use the documented account-opening tool and confirm its result before arranging an opening deposit. Take a separate funding action only with the customer’s authorization and a verified source. If funding is deferred, explain the applicable options and deadline.
3. For closure, verify the account, funds available for any closure fee or required zero balance, pending transactions, notice, and any approval. Explain the applicable prerequisite before acting. For delayed direct deposits, discrepancies, or credits, distinguish timing and holds from a confirmed error, then use the documented investigation or correction flow, including its handoff rule if applicable.
4. For an account referral, check eligibility before recommending an offer. Apply the documented checking tenure rule and rolling history of successful referrals. If the referred product is a business account, look up the offer in the [business product catalog](../banking-business-deposits/references/documents.md).
5. Execute state changes through authorized banking tools. Unlock a discoverable tool only when the KB procedure calls for it and use its returned schema. Confirm each completed action from the tool result and identify unresolved steps separately.
