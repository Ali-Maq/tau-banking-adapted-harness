"""One-turn OpenAI Agents SDK worker. Run with the isolated SDK interpreter."""

import asyncio
import contextlib
import json
import logging
import sys
from importlib.metadata import version
from typing import Any

import litellm
from agents import FunctionTool, ModelSettings
from agents.extensions.models.litellm_model import LitellmModel
from agents.models.interface import ModelTracing
from litellm.types.utils import ModelResponse

logging.getLogger("LiteLLM").setLevel(logging.WARNING)
litellm.suppress_debug_info = True
litellm.drop_params = True
litellm.success_callback = []
litellm.disable_cache()


class _RecordingModel(LitellmModel):
    """Adapt SDK 0.26.0 message normalization to the benchmark trace contract."""

    raw_completion: ModelResponse | None = None

    async def _fetch_response(self, *args, **kwargs):
        response = await super()._fetch_response(*args, **kwargs)
        if not isinstance(response, ModelResponse):
            raise TypeError("Expected one non-streaming provider response")
        self.raw_completion = response
        return response

    def _fix_tool_message_ordering(self, messages):
        # The benchmark validates and groups tool calls before this boundary.
        # SDK 0.26.0 normally splits an Anthropic multi-call turn into pairs.
        # Keep the original grouping so the model sees the same turn structure.
        return messages


async def _reject_tool_execution(context, arguments):
    raise RuntimeError("The τ-Banking environment owns tool execution")


def _to_sdk_items(messages: list[dict]) -> list[dict]:
    items = []
    for message in messages:
        role = message["role"]
        if role == "tool":
            items.append(
                {
                    "type": "function_call_output",
                    "call_id": message["tool_call_id"],
                    "output": message["content"],
                }
            )
            continue
        calls = message.get("tool_calls") or []
        content = message.get("content")
        if content is not None or not calls:
            if not isinstance(content, str):
                raise TypeError("The SDK bridge supports text turns only")
            items.append({"role": role, "content": content})
        for call in calls:
            items.append(
                {
                    "type": "function_call",
                    "call_id": call["id"],
                    "name": call["function"]["name"],
                    "arguments": call["function"]["arguments"],
                }
            )
    return items


async def complete(request: dict[str, Any], model: _RecordingModel) -> dict:
    if request["model"] not in {"claude-sonnet-5-5", "anthropic/claude-sonnet-5-5"}:
        raise ValueError("The isolated SDK adapter expects Sonnet 5.5")
    tools = [
        FunctionTool(
            name=schema["function"]["name"],
            description=schema["function"]["description"],
            params_json_schema=schema["function"]["parameters"],
            strict_json_schema=False,
            on_invoke_tool=_reject_tool_execution,
        )
        for schema in request["tools"] or []
    ]
    extra_args = {"timeout": 120, **request["kwargs"]}
    response = await model.get_response(
        system_instructions=None,
        input=_to_sdk_items(request["messages"]),
        model_settings=ModelSettings(
            tool_choice=request["tool_choice"],
            extra_args=extra_args,
        ),
        tools=tools,
        output_schema=None,
        handoffs=[],
        tracing=ModelTracing.DISABLED,
    )
    raw = model.raw_completion
    model.raw_completion = None
    if raw is None or not raw.choices:
        raise RuntimeError("Missing original provider response")
    # Verify SDK normalization retains tool call identity and ordering; forward
    # the original provider response for τ-Banking's cost and usage accounting.
    original_calls = [
        (call.id, call.function.name, call.function.arguments)
        for call in raw.choices[0].message.tool_calls or []
    ]
    normalized_calls = [
        (item.call_id, item.name, item.arguments)
        for item in response.output
        if item.type == "function_call"
    ]
    if original_calls != normalized_calls:
        raise RuntimeError("SDK normalization changed tool calls")
    return {
        "completion": raw.model_dump(mode="json"),
        "cost": raw._hidden_params.get("response_cost"),
    }


def main() -> None:
    if version("openai-agents") != "0.26.0":
        raise RuntimeError("The bridge requires openai-agents 0.26.0")
    output = sys.stdout
    with contextlib.redirect_stdout(sys.stderr), asyncio.Runner() as runner:
        model = _RecordingModel(model="anthropic/claude-sonnet-5-5")
        for line in sys.stdin:
            try:
                response = runner.run(complete(json.loads(line), model))
            except Exception as exc:
                # Vendor errors can include full request payloads, so only the
                # exception type and HTTP status cross the process boundary.
                status = getattr(exc, "status_code", None)
                detail = type(exc).__name__
                if isinstance(status, int):
                    detail = f"{detail} (HTTP {status})"
                response = {"error": detail}
                model.raw_completion = None
            print(json.dumps(response), file=output, flush=True)


if __name__ == "__main__":
    main()
