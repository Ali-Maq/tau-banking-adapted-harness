"""Record the routing and selected state of a live banking trial."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from loguru import logger

if TYPE_CHECKING:
    from tau2.orchestrator.orchestrator import BaseOrchestrator


class BankingStateTrace:
    """Write one JSON line per transition without recording message content."""

    def __init__(self, directory: Path, simulation_id: str):
        self.directory = directory
        self.path = directory / f"{simulation_id}.jsonl"
        self.enabled = True

    def record(self, orchestrator: "BaseOrchestrator", phase: str, **details) -> None:
        """Append a metadata snapshot of the current live simulation."""
        if not self.enabled:
            return
        try:
            database = orchestrator.environment.tools.db
            record = {
                "timestamp": datetime.now(UTC).isoformat(),
                "simulation_id": orchestrator.simulation_id,
                "task_id": orchestrator.task.id,
                "phase": phase,
                "routing_step": orchestrator.step_count,
                "from_role": getattr(orchestrator, "from_role", None),
                "next_role": getattr(orchestrator, "to_role", None),
                "trajectory_entries": len(orchestrator.trajectory),
                "agent_history_entries": len(
                    getattr(orchestrator.agent_state, "messages", []) or []
                ),
                "customer_history_entries": len(
                    getattr(orchestrator.user_state, "messages", []) or []
                ),
                "recorded_transfer_requests": len(
                    database.human_transfer_requests.data
                ),
                "tool_errors": orchestrator.num_errors,
                "done": orchestrator.done,
                "termination_reason": orchestrator.termination_reason,
                **details,
            }
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(self.path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as output:
                output.write(json.dumps(record) + "\n")
        except (AttributeError, OSError, TypeError, ValueError) as exc:
            self.enabled = False
            logger.warning("Banking state trace disabled after {}", type(exc).__name__)
