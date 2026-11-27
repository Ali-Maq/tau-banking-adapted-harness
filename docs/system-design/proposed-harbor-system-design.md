# Harbor runner, tool dispatch, and grading

Harbor schedules independent trials and stores artifacts. Inside a trial, τ-Banking advances the conversation and changes the simulated database. The SDKs supply model turns. The verifier runs after the conversation and applies the task's native reward rule.

```mermaid
sequenceDiagram
    autonumber
    participant H as Harbor
    participant O as τ-Banking orchestrator
    participant C as Simulated customer
    participant B as Banking agent
    participant E as Tool environment
    participant V as τ-Banking verifier
    participant A as Harbor native analysis

    H->>O: Start the selected task with an isolated database
    loop One model turn or tool batch at a time
        alt Customer is the active role
            O->>C: Send the customer's conversation and tool results
            C-->>O: Return a message or a customer tool request
        else Banking agent is the active role
            O->>B: Send the banker's conversation and tool results
            B-->>O: Return a message or a banking tool request
        end
        opt The active role requested a tool
            O->>O: Run pre-tool hook for the requesting role
            O->>E: Execute the registered call
            E-->>O: Return result and execution status
            O->>O: Run post-tool hook with status and latency
            O-->>O: Append the result to the requesting role's history
        end
    end
    O-->>H: Save the full trace, role-specific traces, and hooks
    H->>V: Grade the saved trace against the task reference
    V-->>H: Return the native reward and individual checks
    H->>A: Read the trace, grade, and DB diff when available
    A-->>H: Save the separate analysis report
```

## Tool boundaries

The banking agent has the read-only knowledge base shell and its registered banking tools. When the policy names a discoverable operation, the agent unlocks it and invokes it with the returned schema through `call_discoverable_agent_tool`. The customer receives a different registry and can call a discoverable customer tool only after the agent offers it. Each tool result goes into the history for its caller. The other role sees what the caller says in conversation.

The OpenAI Agents SDK bridge calls Sonnet 5.5 for both roles. The Claude Agent SDK adapter provides the banking side in the separate two-case live experiment. The orchestrator dispatches tool requests in both modes, including the same pre- and post-call hooks. [Live runner](../../adapted-harness/harbor/live_trial.py) · [Tool trace export](../../adapted-harness/harbor/replay_adapter.py)

## Grading and analysis

The verifier consumes the trace written by the orchestrator. For DB tasks it compares the final simulated state against the reference replay. For Action tasks it checks the recorded calls using the task criteria. The Dev fixture and reference corrections apply only to live runs that declare them in the manifest. The native Harbor analyst reads the evidence after grading and can flag issues the reward does not capture, such as a failed tool call the agent recovered from. [Grader review](native-grader-review.md) · [Dev verifier](../../adapted-harness/harbor/grade_trace.py) · [Published run evidence](../../adapted-harness/evidence/README.md)
