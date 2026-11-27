"""Harbor integrations for grading saved τ-Banking text traces."""

import asyncio
import json
import os
from pathlib import Path

from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext
from harbor.models.trajectories.trajectory import Trajectory
from harbor.models.verifier.result import VerifierResult
from harbor.verifier.base import BaseVerifier

AGENT_NAME = "tau-banking-saved-trace"
CLAUDE_SDK_AGENT_NAME = "tau-banking-claude-sdk"
OPENAI_SDK_AGENT_NAME = "tau-banking-openai-agents-sdk"
VERSION = "1.0"
TRACE_FILE = "tau-trace.json"


def write_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def load_recording(results_path: Path, task_id: str) -> tuple[dict, dict]:
    recorded = json.loads(results_path.read_text(encoding="utf-8"))
    if recorded["info"]["environment_info"]["domain_name"] != "banking_knowledge":
        raise ValueError("Expected a saved banking_knowledge run")
    matches = [row for row in recorded["simulations"] if row["task_id"] == task_id]
    if len(matches) != 1 or not matches[0]["messages"] or matches[0].get("ticks"):
        raise ValueError(f"{task_id} must have exactly one saved text trial")
    return recorded["info"], matches[0]


def to_atif(
    info: dict,
    simulation: dict,
    *,
    agent_name: str = AGENT_NAME,
    hooks_by_call: dict | None = None,
) -> Trajectory:
    """Pair every recorded tool request with its original, full response."""
    messages = list(enumerate(simulation["messages"], 1))
    responses = {m["id"]: (i, m) for i, m in messages if m["role"] == "tool"}
    linked_responses = set()
    steps = []
    for index, message in messages:
        role = message["role"]
        if role == "tool":
            continue
        calls = message.get("tool_calls") or []
        tool_calls = []
        observations = []
        for call in calls:
            call_id = call["id"]
            if call_id in linked_responses:
                raise ValueError(f"Duplicate tool call ID {call_id}")
            result_index, response = responses[call_id]
            linked_responses.add(call_id)
            tool_calls.append(
                {
                    "tool_call_id": call_id,
                    "function_name": call["name"],
                    "arguments": call["arguments"],
                }
            )
            observations.append(
                {
                    "source_call_id": call_id,
                    "content": response["content"],
                    "extra": {
                        "tau_message": result_index,
                        "timestamp": response.get("timestamp"),
                        "execution_status": response.get(
                            "execution_status", "executed"
                        ),
                        "error": response.get("error", False),
                        "tool_hooks": (hooks_by_call or {}).get(call_id),
                    },
                }
            )
        step = {
            "step_id": len(steps) + 1,
            "timestamp": message.get("timestamp"),
            "source": "agent" if role == "assistant" or calls else role,
            "message": message.get("content") or "",
            "extra": {"tau_message": index, "tau_role": role},
        }
        backend = (message.get("raw_data") or {}).get("tau2_model_backend")
        if backend:
            step["extra"]["model_backend"] = backend
        if calls:
            step["tool_calls"] = tool_calls
            step["observation"] = {"results": observations}
            if role == "user":
                # ATIF only allows tool calls on agent-format steps.
                step["message"] = (
                    f"Simulated customer tool call\n{step['message']}".rstrip()
                )
        steps.append(step)
    if linked_responses != responses.keys():
        raise ValueError("The saved trace contains unmatched tool responses")
    return Trajectory.model_validate(
        {
            "schema_version": "ATIF-v1.8",
            "session_id": simulation["id"],
            "agent": {
                "name": agent_name,
                "version": VERSION,
                "model_name": info["agent_info"]["llm"],
            },
            "steps": steps,
            "notes": (
                {
                    OPENAI_SDK_AGENT_NAME: "Both roles use the OpenAI Agents SDK model adapter. τ-Banking executes tools.",
                    CLAUDE_SDK_AGENT_NAME: "Live Claude Agent SDK banking session and native τ-Banking customer.",
                }.get(agent_name, "Original τ-Banking conversation and tool responses.")
            ),
            "extra": {
                "task_id": simulation["task_id"],
                "source_trial": simulation["trial"],
                "retrieval_config": info.get("retrieval_config"),
            },
        }
    )


class SavedTraceAgent(BaseAgent):
    """Import a recorded conversation as a Harbor trial."""

    capabilities = AgentCapabilities(atif=True)

    def __init__(self, *, results_path: str, **kwargs):
        super().__init__(**kwargs)
        self.results_path = Path(results_path)

    @staticmethod
    def name() -> str:
        return AGENT_NAME

    def version(self) -> str:
        return VERSION

    async def setup(self, environment: BaseEnvironment) -> None:
        """The trace importer has no sandbox dependencies."""

    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        info, simulation = load_recording(self.results_path, instruction.strip())
        trajectory = to_atif(info, simulation)
        trace = {
            key: simulation[key]
            for key in (
                "id",
                "task_id",
                "start_time",
                "end_time",
                "duration",
                "termination_reason",
                "language_context",
                "mode",
                "trial",
                "messages",
            )
        }
        # Preserve the visible conversation and tool protocol without provider payloads.
        trace["messages"] = [
            {
                key: message[key]
                for key in (
                    "role",
                    "id",
                    "content",
                    "timestamp",
                    "turn_idx",
                    "tool_calls",
                    "requestor",
                    "error",
                    "execution_status",
                )
                if key in message
            }
            for message in trace["messages"]
        ]
        write_json(self.logs_dir / TRACE_FILE, trace)
        write_json(self.logs_dir / "trajectory.json", trajectory.to_json_dict())


class LiveTraceAgent(SavedTraceAgent):
    """Launch a live banking simulation inside a Harbor trial."""

    def __init__(self, *, tau_python: str, handoff_preflight: bool = False, **kwargs):
        super().__init__(**kwargs)
        self.tau_python = Path(tau_python)
        self.handoff_preflight = handoff_preflight

    def live_options(self) -> tuple[str | Path, ...]:
        return ("--handoff-preflight",) if self.handoff_preflight else ()

    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        task_id = instruction.strip()
        info, _ = load_recording(self.results_path, task_id)
        if self.handoff_preflight:
            info["retrieval_config"] = "terminal_use_handoff_preflight"
        await run_tau_program(
            self.tau_python,
            "live_trial.py",
            self.logs_dir / "live.log",
            self.results_path,
            task_id,
            self.logs_dir,
            *self.live_options(),
        )
        trace = json.loads((self.logs_dir / TRACE_FILE).read_text(encoding="utf-8"))
        hooks_by_call = {}
        hooks_path = self.logs_dir / "tool-hooks.jsonl"
        if hooks_path.exists():
            for line in hooks_path.read_text(encoding="utf-8").splitlines():
                hook = json.loads(line)
                hooks_by_call.setdefault(hook["call_id"], []).append(hook)
        call_ids = {
            call["id"]
            for message in trace["messages"]
            for call in message.get("tool_calls") or []
        }
        if call_ids != hooks_by_call.keys() or any(
            [event["phase"] for event in events] != ["pre", "post"]
            for events in hooks_by_call.values()
        ):
            raise RuntimeError("Tool calls and recorded pre/post hooks do not match")
        trajectory = to_atif(
            info, trace, agent_name=self.name(), hooks_by_call=hooks_by_call
        )
        write_json(self.logs_dir / "trajectory.json", trajectory.to_json_dict())


class ClaudeSdkLiveAgent(LiveTraceAgent):
    @staticmethod
    def name() -> str:
        return CLAUDE_SDK_AGENT_NAME


class OpenAiSdkLiveAgent(LiveTraceAgent):
    """Run both native participants through the OpenAI Agents SDK model adapter."""

    def __init__(self, *, openai_agents_python: str, **kwargs):
        super().__init__(**kwargs)
        self.openai_agents_python = Path(openai_agents_python)

    @staticmethod
    def name() -> str:
        return OPENAI_SDK_AGENT_NAME

    def live_options(self) -> tuple[str | Path, ...]:
        return (
            *super().live_options(),
            "--openai-agents-python",
            self.openai_agents_python,
        )

    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        await super().run(instruction, environment, context)
        trajectory = json.loads(
            (self.logs_dir / "trajectory.json").read_text(encoding="utf-8")
        )
        for role, tau_role in (("banking", "assistant"), ("customer", "user")):
            role_steps = [
                step
                for step in trajectory["steps"]
                if step["extra"]["tau_role"] == tau_role
            ]
            model_steps = [
                step
                for step in role_steps
                if step["extra"]
                .get("model_backend", "")
                .startswith("openai-agents-sdk/")
            ]
            if not model_steps or any(
                step.get("tool_calls")
                and not step["extra"]
                .get("model_backend", "")
                .startswith("openai-agents-sdk/")
                for step in role_steps
            ):
                raise RuntimeError(f"Missing OpenAI Agents SDK provenance for {role}")
            write_json(
                self.logs_dir / f"{role}-tool-trace.json",
                {
                    "role": role,
                    "model_backend": model_steps[0]["extra"]["model_backend"],
                    "model_step_ids": [step["step_id"] for step in model_steps],
                    "steps": [step for step in role_steps if step.get("tool_calls")],
                },
            )


async def run_tau_program(
    python: Path, script: str, log_path: Path, *args: str | Path
) -> None:
    with log_path.open("wb") as log:
        process = await asyncio.create_subprocess_exec(
            str(python),
            "-B",
            str(Path(__file__).with_name(script)),
            *(str(arg) for arg in args),
            cwd=Path(__file__).resolve().parents[2],
            env={
                **os.environ,
                "PYTHON_DOTENV_DISABLED": "1",
                "LITELLM_LOCAL_MODEL_COST_MAP": "True",
            },
            stdout=log,
            stderr=log,
        )
        try:
            returncode = await process.wait()
        except asyncio.CancelledError:
            if process.returncode is None:
                process.kill()
                await process.wait()
            raise
    if returncode:
        raise RuntimeError(f"{script} exited {returncode}. See {log_path}")


class TauBankingVerifier(BaseVerifier):
    """Invoke the existing τ-Banking grader in its own Python environment."""

    def __init__(self, *, results_path: str, tau_python: str, **kwargs):
        super().__init__(**kwargs)
        self.results_path = Path(results_path)
        self.tau_python = Path(tau_python)

    async def verify(self) -> VerifierResult:
        verifier_dir = self.trial_paths.verifier_dir
        grade_path = verifier_dir / "tau-grade.json"
        await run_tau_program(
            self.tau_python,
            "grade_trace.py",
            verifier_dir / "grader.log",
            self.results_path,
            self.task.task_dir.name,
            self.trial_paths.agent_dir / TRACE_FILE,
            grade_path,
        )
        grade = json.loads(grade_path.read_text(encoding="utf-8"))
        return VerifierResult(rewards={"reward": grade["reward"]})
