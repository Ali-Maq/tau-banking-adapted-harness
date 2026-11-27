"""Apply opt-in, versioned Dev reference corrections at verification time."""

import json
import tomllib
from pathlib import Path
from typing import Any

from tau2.data_model.message import ToolCall
from tau2.data_model.tasks import Action, Task

PROFILE = "dev-reference-v2"
STRUCTURED_PROFILE = "dev-reference-v3"
STRUCTURED_TASKS = {"task_048", "task_082", "task_084"}


def _reference(task_id: str) -> dict | None:
    with Path(__file__).with_name("dev_reference_overrides.toml").open("rb") as source:
        return tomllib.load(source).get(task_id)


def reference_profile(task_id: str) -> str | None:
    if task_id in STRUCTURED_TASKS:
        return STRUCTURED_PROFILE
    return PROFILE if _reference(task_id) is not None else None


def _canonical_json(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _canonical_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_canonical_json(item) for item in value]
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _call_arguments(arguments: dict) -> dict:
    decoded = json.loads(arguments["arguments"])
    if not isinstance(decoded, dict):
        raise ValueError("Discoverable tool arguments must be a JSON object")
    canonical = json.dumps(_canonical_json(decoded), sort_keys=True, allow_nan=False)
    return {**arguments, "arguments": canonical}


class StructuredAction(Action):
    """Compare decoded tool arguments while keeping each expected field required."""

    def compare_with_tool_call(self, tool_call: ToolCall) -> bool:
        if tool_call.name != self.name or tool_call.requestor != self.requestor:
            return False
        try:
            actual = _call_arguments(tool_call.arguments)
        except (KeyError, TypeError, ValueError):
            return False
        expected = _call_arguments(self.arguments)
        return expected == actual


def revised_reference(task: Task, profile: str) -> Task:
    override = _reference(task.id)
    criteria = task.evaluation_criteria
    if profile == STRUCTURED_PROFILE and task.id in STRUCTURED_TASKS:
        override = {**(override or {}), "compare_structured_arguments": True}
    elif profile != PROFILE:
        raise ValueError(f"Unknown reference profile for {task.id}: {profile}")
    if override is None or criteria is None:
        raise ValueError(f"Unknown reference profile for {task.id}: {profile}")
    updates = override.get("argument_updates", {})
    actions = list(criteria.actions or [])
    if updates.keys() - {action.action_id for action in actions}:
        raise ValueError(f"Reference update names an unknown action in {task.id}")
    revised = []
    for action in actions:
        if action.action_id in updates:
            arguments = action.arguments
            inner = json.loads(arguments["arguments"])
            inner.update(updates[action.action_id])
            action = action.model_copy(
                update={"arguments": {**arguments, "arguments": json.dumps(inner)}}
            )
        revised.append(action)
    revised.extend(
        Action.model_validate(row) for row in override.get("additional_actions", [])
    )
    if len({action.action_id for action in revised}) != len(revised):
        raise ValueError(f"Duplicate reference action IDs in {task.id}")
    if override.get("compare_structured_arguments"):
        revised = [
            StructuredAction.model_validate(action.model_dump())
            if action.name == "call_discoverable_agent_tool"
            else action
            for action in revised
        ]
    return task.model_copy(
        update={"evaluation_criteria": criteria.model_copy(update={"actions": revised})}
    )
