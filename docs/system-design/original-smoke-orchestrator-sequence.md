# Original SMOKE Orchestrator Sequence

```mermaid
sequenceDiagram
    autonumber
    participant CLI as run.sh
    participant R as Python runner
    participant O as Python orchestrator
    participant C as Customer · Sonnet 5.5
    participant A as Banking agent · Sonnet 5.5
    participant E as Local tools and simulated DB
    participant G as Benchmark evaluator

    CLI->>R: Load the six SMOKE task IDs
    R->>O: Start one simulation for this task
    O->>E: Initialize the task's tool and database state
    O->>O: Queue the default agent greeting

    loop Until the simulation stops
        alt Customer is next
            O->>C: Deliver agent text or the customer's tool result
            C-->>O: Return customer text, a tool request, or a stop
        else Banking agent is next
            O->>A: Deliver customer text or the agent's tool result
            A-->>O: Return agent text, a tool request, or a stop
        else A tool request is pending
            O->>E: Execute the requested tool with its arguments
            E-->>O: Return search output, a banking result, or an error
            O->>O: Log the result and schedule the caller's next turn
        end
    end

    O-->>R: Return the trace and stop reason
    R->>G: Evaluate the trace against the task criteria
    G-->>R: Return the reward and check details
    R->>R: Save the graded simulation in results.json
```
