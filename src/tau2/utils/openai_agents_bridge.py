"""Route opt-in Sonnet turns to an isolated OpenAI Agents SDK worker."""

import json
import os
import selectors
import subprocess
import tempfile
import threading
import weakref
from pathlib import Path
from typing import Any

from litellm.main import ModelResponse

_workers = threading.local()
_RESPONSE_TIMEOUT_SECONDS = 240


def _stop_process(process: subprocess.Popen) -> None:
    """Close the pipes and reap a worker when its runner thread exits."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    process.stdin.close()
    process.stdout.close()


class _Worker:
    def __init__(self, python: str, anthropic_key: str):
        script = Path(__file__).with_name("openai_agents_worker.py")
        self.python = python
        self.process = subprocess.Popen(
            [python, "-I", str(script)],
            cwd=tempfile.gettempdir(),
            env={
                "ANTHROPIC_API_KEY": anthropic_key,
                "OPENAI_AGENTS_DISABLE_TRACING": "1",
                "PYTHON_DOTENV_DISABLED": "1",
                "LITELLM_LOCAL_MODEL_COST_MAP": "True",
            },
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
        )
        self.close = weakref.finalize(self, _stop_process, self.process)

    def complete(self, request: dict[str, Any]) -> ModelResponse:
        try:
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()
            with selectors.DefaultSelector() as selector:
                selector.register(self.process.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=_RESPONSE_TIMEOUT_SECONDS):
                    raise TimeoutError("OpenAI Agents SDK worker response timed out")
                line = self.process.stdout.readline()
            if not line:
                raise RuntimeError("OpenAI Agents SDK worker exited without a reply")
            response = json.loads(line)
        except (OSError, ValueError, RuntimeError):
            # Do not resend this turn on transport failure. The upstream request
            # may have completed even though the worker did not return its reply.
            self.close()
            raise
        if "error" in response:
            raise RuntimeError(f"OpenAI Agents SDK turn failed: {response['error']}")
        result = ModelResponse(**response["completion"])
        if response.get("cost") is not None:
            result._hidden_params["response_cost"] = response["cost"]
        return result


def complete_with_openai_agents(
    python: str,
    *,
    model: str,
    messages: list[dict],
    tools: list[dict] | None,
    tool_choice: str | None,
    **kwargs: Any,
) -> ModelResponse:
    """Run one model turn; tool execution and state stay in the τ-Banking process."""
    worker = getattr(_workers, "current", None)
    if worker is None or worker.python != python or worker.process.poll() is not None:
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError(
                "OpenAI Agents SDK Sonnet turns require ANTHROPIC_API_KEY"
            )
        if worker is not None:
            worker.close()
        worker = _workers.current = _Worker(python, key)
    return worker.complete(
        {
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": tool_choice,
            "kwargs": kwargs,
        },
    )
