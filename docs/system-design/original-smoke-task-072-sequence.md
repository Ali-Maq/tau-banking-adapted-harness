# Original SMOKE Task 072 Sequence

```mermaid
sequenceDiagram
    participant C as Simulated customer
    participant A as Banking agent
    participant O as Python orchestrator
    participant E as Local tools and simulated DB
    participant G as Evaluator

    Note over C,O: Python routes all conversation messages
    O-->>C: [1] Send the default greeting
    C->>A: [2] Ask about November ATM fees on two accounts
    A->>O: [3] Search the knowledge base
    O->>E: Run shell
    E-->>O: [4] Return the index and ATM file matches
    A->>C: [5] Ask for two identity fields
    C-->>A: [6] Provide identity details
    A->>O: [7, 10] Look up customer and time, then verify and read policy
    O->>E: Execute each call in order
    E-->>O: [8–9, 11–12] Return record, time, verification confirmation, and policy
    Note over E: [11] Insert verification record
    A->>O: [13, 15, 18, 20] Find, unlock, and call account lookup tools
    O->>E: Execute each call in order
    E-->>O: [14, 16–17, 19, 21–22] Return docs, schemas, accounts, and transactions
    Note over E: [19, 21] Insert two tool-use records
    A->>O: [23, 25] Cross-check Light Green policy and unlock credit tool
    O->>E: Execute shell and unlock
    E-->>O: [24, 26] Return policy matches and credit schema
    A->>O: [27] Request two fee refunds in one model turn
    O->>E: Execute Bluest credit, then Light Green credit
    E-->>O: [28, 29] Return posted transaction IDs and new balances
    Note over E: [28, 29] Update both balances and insert both posted transactions
    A->>C: [30–34] Explain refunds and answer follow-ups
    C-->>O: [35] End the conversation
    O->>G: Submit the completed trace for evaluation
    G-->>O: DB matched, reward 1.0
```
