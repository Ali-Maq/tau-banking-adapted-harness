"""Offline tests for the optional OpenAI Agents SDK bridge."""

import os
import subprocess
import textwrap
from pathlib import Path

import pytest
from litellm.main import ModelResponse

from tau2.data_model.message import UserMessage
from tau2.utils import llm_utils, openai_agents_bridge


@pytest.mark.parametrize("role", ["agent_response", "user_simulator_response"])
def test_sdk_roles_keep_provider_provenance(monkeypatch, role):
    def fake_completion(python, **kwargs):
        assert python == "/isolated/bin/python"
        assert kwargs["model"] == "claude-sonnet-5-5"
        response = ModelResponse(
            id="provider-id",
            model=kwargs["model"],
            choices=[{"message": {"role": "assistant", "content": "reply"}}],
        )
        response._hidden_params["response_cost"] = 0.01
        return response

    monkeypatch.setenv("TAU2_OPENAI_AGENTS_PYTHON", "/isolated/bin/python")
    monkeypatch.setattr(
        openai_agents_bridge, "complete_with_openai_agents", fake_completion
    )
    result = llm_utils.generate(
        "claude-sonnet-5-5", [UserMessage(role="user", content="hello")], call_name=role
    )
    assert result.raw_data["id"] == "provider-id"
    assert result.raw_data["tau2_model_backend"] == "openai-agents-sdk/0.26.0"
    assert result.cost == 0.01


def test_sdk_worker_preserves_grouped_tool_calls():
    repo = Path(__file__).resolve().parents[1]
    python = Path(
        os.environ.get(
            "TAU2_OPENAI_AGENTS_PYTHON", repo / ".venv-openai-agents/bin/python"
        )
    )
    if not python.is_file():
        pytest.skip("Optional OpenAI Agents SDK worker is not installed")
    script = textwrap.dedent("""
        import asyncio
        import importlib.util
        import sys
        from unittest.mock import patch

        from litellm.types.utils import ModelResponse

        spec = importlib.util.spec_from_file_location('sdk_worker', sys.argv[1])
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)

        def call(call_id, n):
            return {'id': call_id, 'type': 'function', 'function': {
                'name': 'read', 'arguments': f'{{"n": {n}}}',
            }}

        calls = [call('input-1', 1), call('input-2', 2)]
        request = {
            'model': 'claude-sonnet-5-5',
            'messages': [
                {'role': 'system', 'content': 'Caller policy'},
                {'role': 'user', 'content': 'Read two records'},
                {'role': 'assistant', 'content': None, 'tool_calls': calls},
                {'role': 'tool', 'content': 'one', 'tool_call_id': 'input-1'},
                {'role': 'tool', 'content': 'two', 'tool_call_id': 'input-2'},
            ],
            'tools': [{'type': 'function', 'function': {
                'name': 'read', 'description': 'Read a record', 'parameters': {
                    'type': 'object', 'properties': {'n': {'type': 'integer'}},
                },
            }}],
            'tool_choice': 'auto', 'kwargs': {'num_retries': 3},
        }
        expected_calls = [call('output-1', 3), call('output-2', 4)]
        fake = ModelResponse(id='provider-id', model='claude-sonnet-5-5', choices=[{
            'message': {'role': 'assistant', 'tool_calls': expected_calls},
        }])
        with patch.object(worker.litellm, 'acompletion', return_value=fake) as upstream:
            reply = asyncio.run(worker.complete(
                request, worker._RecordingModel(model='anthropic/claude-sonnet-5-5'),
            ))
        wire = upstream.await_args.kwargs
        assert wire['messages'] == request['messages']
        assert wire['tools'][0]['function'].pop('strict') is False
        assert wire['tools'] == request['tools']
        assert reply['completion']['choices'][0]['message']['tool_calls'] == expected_calls
        assert reply['completion']['id'] == 'provider-id'
    """)
    result = subprocess.run(
        [python, "-I", "-c", script, repo / "src/tau2/utils/openai_agents_worker.py"],
        env={
            "OPENAI_AGENTS_DISABLE_TRACING": "1",
            "PYTHON_DOTENV_DISABLED": "1",
            "LITELLM_LOCAL_MODEL_COST_MAP": "True",
        },
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
