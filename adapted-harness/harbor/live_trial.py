"""Run a live τ-Banking Harbor trial through an agent SDK."""

import argparse
import asyncio
import json
import os
import time
from collections import defaultdict, deque
from pathlib import Path
from tempfile import TemporaryDirectory

from customer_scenario import clarified_dev_scenario, scenario_profile
from dev_reference import reference_profile
from dotenv import dotenv_values
from loguru import logger

from tau2.data_model.message import AssistantMessage, ToolCall, ToolMessage
from tau2.data_model.simulation import Results, TerminationReason, TextRunConfig
from tau2.orchestrator.orchestrator import Orchestrator, Role, ToolCallHooks
from tau2.runner.build import build_text_orchestrator
from tau2.utils.utils import get_now

PREFIX = "mcp__tau_banking__"


class RecordedToolHooks(ToolCallHooks):
    def __init__(self, path: Path):
        self.path = path

    def record(self, phase: str, call: ToolCall, **details) -> None:
        event = {
            "phase": phase,
            "call_id": call.id,
            "tool": call.name,
            "role": call.requestor,
            "timestamp": get_now(),
            **details,
        }
        with self.path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(event) + "\n")

    def before(self, simulation_id: str, call: ToolCall) -> None:
        self.record("pre", call)

    def after(
        self,
        simulation_id: str,
        call: ToolCall,
        result: ToolMessage | None,
        elapsed_seconds: float,
    ) -> None:
        self.record(
            "post",
            call,
            status=result.execution_status if result else "raised",
            error=result.error if result else True,
            elapsed_ms=round(elapsed_seconds * 1000, 3),
        )


class BankingSDK:
    def __init__(self, orchestrator: Orchestrator, model: str, workspace: str):
        from claude_agent_sdk import (
            ClaudeAgentOptions,
            ClaudeSDKClient,
            HookMatcher,
            create_sdk_mcp_server,
        )

        self.orchestrator = orchestrator
        self.pending = defaultdict(deque)
        self.executed = {}
        schemas = [
            t.openai_schema["function"] for t in orchestrator.environment.get_tools()
        ]
        self.tool_names = {PREFIX + schema["name"] for schema in schemas}
        server = create_sdk_mcp_server(
            "tau_banking", tools=[self.wrap_tool(schema) for schema in schemas]
        )
        options = ClaudeAgentOptions(
            model=model,
            system_prompt=(
                orchestrator.agent.system_prompt
                + f"\nYour opening message was: {orchestrator.message.content}"
            ),
            cwd=workspace,
            tools=[],
            allowed_tools=sorted(self.tool_names),
            permission_mode="dontAsk",
            mcp_servers={"tau_banking": server},
            strict_mcp_config=True,
            setting_sources=[],
            max_turns=50,
            max_budget_usd=15,
            hooks={"PreToolUse": [HookMatcher(hooks=[self.remember_call])]},
            env={
                "CLAUDE_CONFIG_DIR": workspace,
                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            },
        )
        self.client = ClaudeSDKClient(options)

    @staticmethod
    def call_key(name: str, arguments: dict) -> tuple[str, str]:
        return name, json.dumps(arguments, sort_keys=True, ensure_ascii=False)

    async def remember_call(self, event, call_id, context):
        """Correlate the SDK's tool ID with its in-process MCP handler."""
        name = event["tool_name"]
        if name not in self.tool_names or not call_id:
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": "Only the τ-Banking toolkit is enabled.",
                }
            }
        self.pending[self.call_key(name, event["tool_input"])].append(call_id)
        return {}

    def wrap_tool(self, schema: dict):
        from claude_agent_sdk import ToolAnnotations, tool

        name = schema["name"]

        @tool(
            name,
            schema["description"],
            schema["parameters"],
            annotations=ToolAnnotations(readOnlyHint=False, maxResultSizeChars=200000),
        )
        async def invoke(arguments):
            pending = self.pending[self.call_key(PREFIX + name, arguments)]
            if not pending:
                raise RuntimeError(f"No SDK call ID for {name}")
            call = ToolCall(id=pending.popleft(), name=name, arguments=arguments)
            if call.id in self.executed:
                raise RuntimeError(f"Duplicate SDK call ID {call.id}")
            request = AssistantMessage(role="assistant", tool_calls=[call])
            result = self.orchestrator._execute_tool_calls([call])[0]
            self.orchestrator.trajectory.extend([request, result])
            self.orchestrator.step_count += 2
            self.executed[call.id] = call
            return {
                "content": [{"type": "text", "text": result.content or ""}],
                "isError": result.error,
            }

        return invoke

    async def reply(self, text: str, model: str) -> AssistantMessage:
        from claude_agent_sdk import AssistantMessage as SDKAssistantMessage
        from claude_agent_sdk import ResultMessage, TextBlock, ToolUseBlock

        self.pending.clear()
        self.executed.clear()
        await self.client.query(text)
        last_text_message = None
        result = None
        observed = {}
        async for message in self.client.receive_response():
            if isinstance(message, SDKAssistantMessage):
                for block in message.content:
                    if isinstance(block, ToolUseBlock):
                        observed[block.id] = (block.name, block.input)
                        last_text_message = None
                    elif isinstance(block, TextBlock):
                        last_text_message = block.text
            elif isinstance(message, ResultMessage):
                result = message
        if result is None or result.is_error or result.subtype != "success":
            status = result.api_error_status if result else None
            subtype = result.subtype if result else "missing"
            raise RuntimeError(
                f"Claude Agent SDK response failed: {subtype} (HTTP {status})"
            )
        if observed != {
            call.id: (PREFIX + call.name, call.arguments)
            for call in self.executed.values()
        }:
            raise RuntimeError("SDK tool requests differ from native tool executions")
        if result.model_usage and model not in result.model_usage:
            raise RuntimeError(f"SDK did not report the requested model {model}")
        response = result.result or last_text_message
        if not response:
            raise RuntimeError(
                "Claude Agent SDK did not return a customer-facing reply"
            )
        return AssistantMessage(
            role="assistant",
            content=response,
            cost=result.total_cost_usd,
        )


async def run_claude_sdk(orchestrator: Orchestrator, bank_model: str):
    orchestrator._run_start_time = get_now()
    orchestrator._run_start_perf = time.perf_counter()
    orchestrator.initialize()
    with TemporaryDirectory(prefix="tau-claude-session-") as workspace:
        banking = BankingSDK(orchestrator, bank_model, workspace)
        async with banking.client:
            while not orchestrator.done:
                if orchestrator.to_role == Role.AGENT:
                    reply = await banking.reply(
                        orchestrator.message.content, bank_model
                    )
                    orchestrator.trajectory.append(reply)
                    orchestrator.message = reply
                    orchestrator.from_role = Role.AGENT
                    orchestrator.to_role = Role.USER
                    orchestrator.step_count += 1
                else:
                    orchestrator.step()
                if not orchestrator.done:
                    orchestrator._check_termination()
    return orchestrator._finalize()


def run_openai_agents_sdk(
    orchestrator: Orchestrator, sdk_python: Path, output_dir: Path
):
    os.environ["TAU2_OPENAI_AGENTS_PYTHON"] = str(sdk_python)
    for role, participant in (
        ("banking", orchestrator.agent),
        ("customer", orchestrator.user),
    ):
        tools = {tool.name: tool for tool in participant.tools or []}
        if len(tools) != len(participant.tools or []):
            raise ValueError(f"Duplicate tool names in {role} registry")
        participant.tools = list(tools.values()) if tools else participant.tools
        (output_dir / f"{role}-tools.json").write_text(
            json.dumps(
                {name: tool.openai_schema for name, tool in tools.items()}, indent=2
            )
            + "\n",
            encoding="utf-8",
        )
    return orchestrator.run()


async def run(
    results_path: Path,
    task_id: str,
    output_dir: Path,
    openai_agents_python: Path | None = None,
    handoff_preflight: bool = False,
) -> None:
    repo = Path(__file__).resolve().parents[2]
    key = os.getenv("ANTHROPIC_API_KEY") or dotenv_values(repo / ".env").get(
        "ANTHROPIC_API_KEY"
    )
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is required for the live trial")
    os.environ["ANTHROPIC_API_KEY"] = key
    logger.remove()
    logger.add(lambda message: print(message, end="", flush=True), level="WARNING")
    recorded = Results.model_validate_json(results_path.read_text(encoding="utf-8"))
    task = next(task for task in recorded.tasks if task.id == task_id)
    original = next(row for row in recorded.simulations if row.task_id == task_id)
    info = recorded.info
    retrieval_config = info.retrieval_config
    scenario_adjusted = False
    scenario_revision = None
    if handoff_preflight:
        if retrieval_config != "terminal_use":
            raise ValueError("Handoff preflight requires a terminal_use baseline")
        retrieval_config = "terminal_use_handoff_preflight"
        scenario_revision = scenario_profile(task.id)
        clarified = clarified_dev_scenario(task, scenario_revision)
        scenario_adjusted = clarified is not task
        task = clarified
    bank_model = info.agent_info.llm.removeprefix("anthropic/")
    user_model = "anthropic/" + info.user_info.llm.removeprefix("anthropic/")
    if openai_agents_python is not None and {
        bank_model,
        user_model.removeprefix("anthropic/"),
    } != {"claude-sonnet-5-5"}:
        raise ValueError(
            "The OpenAI Agents SDK bridge requires Sonnet 5.5 for both roles"
        )
    config = TextRunConfig(
        domain="banking_knowledge",
        agent="llm_agent",
        user="user_simulator",
        retrieval_config=retrieval_config,
        retrieval_config_kwargs=info.retrieval_config_kwargs,
        llm_agent=bank_model,
        llm_user=user_model,
        llm_args_agent=info.agent_info.llm_args,
        llm_args_user=info.user_info.llm_args,
        seed=info.seed,
        max_steps=info.max_steps,
        max_errors=info.max_errors,
    )
    orchestrator = build_text_orchestrator(config, task, seed=original.seed)
    (output_dir / "banking-live-config.json").write_text(
        json.dumps(
            {
                "retrieval_config": retrieval_config,
                "customer_scenario_adjusted": scenario_adjusted,
                "customer_scenario_profile": scenario_revision,
                "reference_profile": reference_profile(task_id)
                if handoff_preflight
                else None,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    orchestrator.tool_call_hooks = RecordedToolHooks(output_dir / "tool-hooks.jsonl")
    if openai_agents_python is None:
        simulation = await run_claude_sdk(orchestrator, bank_model)
    else:
        simulation = run_openai_agents_sdk(
            orchestrator, openai_agents_python, output_dir
        )
    if simulation.termination_reason not in {
        TerminationReason.USER_STOP,
        TerminationReason.AGENT_STOP,
    }:
        print(
            f"Trial terminated with {simulation.termination_reason.value}", flush=True
        )
    simulation.language_context = orchestrator.call_context.language
    simulation.trial = 0
    (output_dir / "tau-trace.json").write_text(
        simulation.model_dump_json(
            indent=2, exclude={"policy", "review", "reward_info"}
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("task_id")
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--openai-agents-python", type=Path)
    parser.add_argument("--handoff-preflight", action="store_true")
    args = parser.parse_args()
    asyncio.run(
        run(
            args.results,
            args.task_id,
            args.output_dir,
            args.openai_agents_python,
            args.handoff_preflight,
        )
    )
