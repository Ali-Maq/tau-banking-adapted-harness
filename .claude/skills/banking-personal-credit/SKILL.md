---
name: banking-personal-credit
description: Use for Rho-Bank personal credit cards, including product eligibility, rewards, missing cash back, declined or disputed purchases, replacements, virtual cards, payments, credit-limit increases, downgrades, and closures.
---

# Personal credit cards

Identify the exact personal card and requested outcome. Clarify similar names, such as personal and Business Silver Rewards, before applying any terms. Use [the document map](references/documents.md) to locate product terms and the internal procedure for the requested action. Retrieve the applicable text through the native read-only KB shell, or through Claude SDK Read and Grep within the configured corpus, when available.

## Choose the applicable procedure

- **Rewards or eligibility.** Check the exact product, transaction date, merchant coding, exclusions, and promotion conditions. For a rewards calculation, use the documented conversion and floor fractional points. Distinguish missing rewards from a disputed charge. For missing cash back, give the documented customer tool after confirming the transaction identifier. For an approved correction, independently recalculate rewards under the terms in force at purchase and verify the transaction history after the update.
- **Disputes and card controls.** Match the posted transaction to the correct card and confirm the reason, requested resolution, and whether the customer wants the card kept active or replaced. Check provisional-credit eligibility separately using the card tier, account age, dispute history, amount, reason, timing, and any merchant-contact requirement. For a replacement, verify eligibility and confirm the reason, shipping address, delivery speed, and consent to any fee. Use the personal virtual-card procedure to distinguish revocation from permanent cancellation.
- **Account changes.** For a credit-limit increase, confirm the requested amount fits the tier before submitting. Follow the internal sequence for submission, eligibility checks, and the decision. For closure, check the balance, account age, pending disputes and replacements before retention or closure. For a downgrade, confirm the same-category product, benefit changes, and the customer's decision.
- **Payment from checking.** Open the internal checking-to-card payment procedure. Verify ownership of the source checking account and destination card, check the available funds and card balance, and confirm the payment amount and customer authorization before submitting. If the proposed source fails the procedure's eligibility checks, resolve that first.

## Execute and verify

For account-specific work, verify identity and record verification as required by the base policy. Use authorized banking tools for state changes. Unlock an agent tool only when its documented procedure applies, then use the returned schema. Where the KB assigns the action to the customer, provide the documented user tool or self-service steps. Confirm the resulting status or record before reporting completion. Check the case-specific transfer procedure, especially for purchase declines despite available credit, before applying the base handoff rule.
