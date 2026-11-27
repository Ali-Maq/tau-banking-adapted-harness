"""Export the recorded τ-Banking dialogue, tools, and native scores to local Langfuse."""

import argparse
import ipaddress
import json
import os
import re
import time
from collections import Counter, defaultdict, deque
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, urlsplit
from uuid import NAMESPACE_URL, uuid5

import httpx

from tau2.data_model.message import (
    AssistantMessage,
    MultiToolMessage,
    ToolMessage,
    UserMessage,
)
from tau2.data_model.simulation import Results, SimulationRun

DOMAIN = "banking_knowledge"
ENVIRONMENT = "tau-banking-local"
REWARD_NAME = "tau_banking_reward"
SECRET_PATTERN = re.compile(
    r"\b(?:sk-[\w-]{16,}|pk-lf-[\w-]{16,}|Bearer\s+[\w.-]{16,})",
    re.IGNORECASE,
)
SECRET_FIELDS = frozenset(
    {"authorization", "api_key", "password", "pin", "new_pin", "current_pin", "cvv"}
)


class ExportError(RuntimeError):
    """A safe error to show without including keys or telemetry payloads."""

    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status


def _id(*parts: object) -> str:
    name = json.dumps(parts, separators=(",", ":"))
    return str(uuid5(NAMESPACE_URL, name))


def _timestamp(value: str) -> datetime:
    # τ-bench text timestamps without an offset represent source host local time.
    return datetime.fromisoformat(value).astimezone(UTC)


def _clean(value):
    if isinstance(value, dict):
        return {
            _clean(key): "[redacted]" if key.lower() in SECRET_FIELDS else _clean(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_clean(item) for item in value]
    if isinstance(value, str):
        # Discoverable banking calls carry a JSON object encoded into a string.
        if value.lstrip().startswith("{"):
            try:
                obj = json.loads(value)
            except json.JSONDecodeError:
                pass
            else:
                return json.dumps(_clean(obj), ensure_ascii=False)
        value = SECRET_PATTERN.sub("[redacted]", value)
        if len(value) > 120_000:
            value = value[:120_000] + "\n[truncated]"
        return value
    return value


def _event(kind: str, body: dict, timestamp: str) -> dict:
    return {
        "id": _id("tau2", "ingestion", kind, body["id"]),
        "type": kind,
        "timestamp": timestamp,
        "body": {**body, "environment": ENVIRONMENT},
    }


def _observations(
    simulation: SimulationRun, trace_id: str, models: dict[str, str | None]
):
    messages = [
        part
        for message in simulation.get_messages()
        for part in (
            message.tool_messages
            if isinstance(message, MultiToolMessage)
            else [message]
        )
    ]
    # Match sequentially, including parallel calls returned in a different order.
    tool_results = defaultdict(deque)
    for index, message in enumerate(messages):
        if isinstance(message, ToolMessage) and message.id:
            tool_results[(message.requestor, message.id)].append((index, message))

    for index, message in enumerate(messages):
        if not isinstance(message, (AssistantMessage, UserMessage)):
            continue
        role = message.role
        model = models[role]
        end = _timestamp(message.timestamp or simulation.start_time)
        elapsed = message.generation_time_seconds
        start = end - timedelta(seconds=elapsed) if elapsed is not None else end
        calls = message.tool_calls or []
        turn = {
            "id": _id(trace_id, "turn", index),
            "traceId": trace_id,
            "name": "agent turn" if role == "assistant" else "simulated customer turn",
            "startTime": start.isoformat(),
            "endTime": end.isoformat(),
            "output": {
                "message": _clean(message.content) if not message.is_audio else None,
                "tool_calls": [_clean(call.name) for call in calls],
            },
            "metadata": {"message_index": index, "turn_idx": message.turn_idx},
        }
        kind = "span-create"
        if model and (message.usage or message.cost is not None or elapsed is not None):
            kind = "generation-create"
            turn["model"] = model
            backend = (message.raw_data or {}).get("tau2_model_backend")
            if backend:
                turn["metadata"]["model_backend"] = _clean(backend)
            usage = message.usage or {}
            turn["usageDetails"] = {
                target: usage[source]
                for source, target in (
                    ("prompt_tokens", "input"),
                    ("completion_tokens", "output"),
                )
                if usage.get(source) is not None
            }
            if message.cost is not None:
                turn["costDetails"] = {"total": message.cost}
        yield kind, turn

        for call_index, call in enumerate(calls):
            responses = tool_results[(call.requestor, call.id)] if call.id else deque()
            while responses and responses[0][0] <= index:
                responses.popleft()
            result = responses.popleft()[1] if responses else None
            observation = {
                "id": _id(trace_id, "tool", index, call_index),
                "traceId": trace_id,
                "parentObservationId": turn["id"],
                "name": _clean(call.name),
                "startTime": end.isoformat(),
                "input": _clean(call.arguments),
                "metadata": {
                    "requestor": call.requestor,
                    "message_index": index,
                    "execution_status": result.execution_status
                    if result
                    else "unobserved",
                },
            }
            if result is not None:
                result_time = _timestamp(result.timestamp) if result.timestamp else end
                observation["endTime"] = max(end, result_time).isoformat()
                observation["output"] = _clean(result.content)
                if result.error:
                    observation["level"] = "ERROR"
            yield "span-create", observation


def _trace_events(results: Results, run_name: str):
    info = results.info
    if info.environment_info.domain_name != DOMAIN:
        raise ExportError("This exporter accepts only τ-Banking runs.")
    models = {"assistant": info.agent_info.llm, "user": info.user_info.llm}
    session_id = _id("tau2", DOMAIN, run_name, results.timestamp)
    now = datetime.now(UTC).isoformat()
    for sim in results.simulations:
        if sim.mode != "half_duplex":
            raise ExportError("This exporter accepts only half-duplex text runs.")
        trace_id = _id("tau2", DOMAIN, sim.id)
        trace = {
            "id": trace_id,
            "name": f"τ-Banking {_clean(sim.task_id)}",
            "timestamp": _timestamp(sim.start_time).isoformat(),
            "sessionId": session_id,
            "public": False,
            "tags": [DOMAIN, _clean(info.retrieval_config or "default")],
            "metadata": {
                "run_name": _clean(run_name),
                "simulation_id": sim.id,
                "task_id": _clean(sim.task_id),
                "trial": sim.trial,
                "git_commit": _clean(info.git_commit),
                "retrieval_config": _clean(info.retrieval_config),
                "agent_model": models["assistant"],
                "customer_model": models["user"],
            },
            "output": {
                "termination_reason": sim.termination_reason.value,
                "duration_seconds": sim.duration,
            },
        }
        events = [_event("trace-create", trace, now)]
        events.extend(
            _event(kind, body, now)
            for kind, body in _observations(sim, trace_id, models)
        )
        reward = sim.reward_info
        if reward is not None:
            finished = _timestamp(sim.end_time or sim.start_time).isoformat()
            checks = reward.action_checks or []
            events.append(
                _event(
                    "span-create",
                    {
                        "id": _id(trace_id, "native-grader"),
                        "traceId": trace_id,
                        "name": "native grader",
                        "startTime": finished,
                        "endTime": finished,
                        "output": {
                            "reward": reward.reward,
                            "reward_basis": reward.reward_basis,
                            "db_match": reward.db_check.db_match
                            if reward.db_check is not None
                            else None,
                            "action_checks_matched": sum(c.action_match for c in checks),
                            "action_checks_total": len(checks),
                        },
                    },
                    now,
                )
            )
            score = {
                "id": _id(trace_id, "score", REWARD_NAME),
                "traceId": trace_id,
                "name": REWARD_NAME,
                "value": reward.reward,
                "dataType": "NUMERIC",
            }
            events.append(_event("score-create", score, now))
        yield events


def _local_origin(raw_url: str) -> str:
    message = "LANGFUSE_BASE_URL must be a loopback HTTP(S) origin with no path."
    try:
        parts = urlsplit(raw_url)
        host = "127.0.0.1" if parts.hostname == "localhost" else parts.hostname
        address = ipaddress.ip_address(host)
        port = parts.port
    except ValueError:
        raise ExportError(message) from None
    if (
        parts.scheme not in {"http", "https"}
        or not address.is_loopback
        or parts.username is not None
        or parts.password is not None
        or parts.path not in {"", "/"}
        or parts.query
        or parts.fragment
    ):
        raise ExportError(message)
    host = str(address) if address.version == 4 else f"[{address}]"
    return f"{parts.scheme}://{host}" + (f":{port}" if port else "")


def _client() -> httpx.Client:
    names = ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
    values = [os.environ.get(name) for name in names]
    missing = [name for name, value in zip(names, values) if not value]
    if missing:
        raise ExportError("Set " + ", ".join(missing) + " for local Langfuse.")
    origin, public_key, secret_key = values
    return httpx.Client(
        base_url=_local_origin(origin),
        auth=(public_key, secret_key),
        timeout=10.0,
        follow_redirects=False,
        trust_env=False,
    )


def _request(client: httpx.Client, method: str, endpoint: str, **kwargs) -> dict:
    try:
        response = client.request(method, endpoint, **kwargs)
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        raise ExportError(
            f"Langfuse {method} returned HTTP {status}.", status=status
        ) from None
    except (httpx.RequestError, ValueError):
        raise ExportError(
            f"Langfuse {method} failed or returned invalid JSON."
        ) from None
    if not isinstance(result, dict):
        raise ExportError(f"Langfuse {method} returned an unexpected response.")
    return result


def _project_link(client: httpx.Client) -> str:
    projects = _request(client, "GET", "/api/public/projects").get("data") or []
    expected = os.environ.get("LANGFUSE_PROJECT_ID")
    selected = [
        project["id"]
        for project in projects
        if not expected or project["id"] == expected
    ]
    if len(selected) != 1:
        raise ExportError(
            "The Langfuse keys must identify one project. Set LANGFUSE_PROJECT_ID "
            "if the key can access more than one."
        )
    return f"{str(client.base_url).rstrip('/')}/project/{quote(selected[0], safe='')}"


def _batches(events: list[dict]):
    batch = []
    size = 0
    for event in events:
        added = len(json.dumps(event, ensure_ascii=False).encode()) + 2
        if batch and (size + added > 1_500_000 or len(batch) >= 35):
            yield batch
            batch, size = [], 0
        batch.append(event)
        size += added
    if batch:
        yield batch


def _ingest(client: httpx.Client, events: list[dict]) -> None:
    for batch in _batches(events):
        reply = _request(client, "POST", "/api/public/ingestion", json={"batch": batch})
        accepted = {item["id"] for item in reply.get("successes", [])}
        if reply.get("errors") or accepted != {event["id"] for event in batch}:
            raise ExportError("Langfuse did not accept all trace events.")


def _verify(client: httpx.Client, traces: list[list[dict]]) -> None:
    """Read back each trace, its observations, and the native score."""
    deadline = time.monotonic() + 60
    pending = {trace[0]["body"]["id"]: trace[1:] for trace in traces}
    while pending:
        for trace_id, events in list(pending.items()):
            try:
                found = _request(client, "GET", f"/api/public/traces/{trace_id}")
            except ExportError as exc:
                if exc.status in {404, 429, 502, 503, 504}:
                    continue
                raise
            if found.get("id") != trace_id:
                continue
            observations = {item["id"] for item in found.get("observations", [])}
            scores = {item["id"]: item["value"] for item in found.get("scores", [])}
            if all(
                scores.get(event["body"]["id"]) == event["body"]["value"]
                if event["type"] == "score-create"
                else event["body"]["id"] in observations
                for event in events
            ):
                del pending[trace_id]
        if pending:
            if time.monotonic() >= deadline:
                raise ExportError(
                    f"Langfuse readback is incomplete for {len(pending)} trace(s)."
                )
            time.sleep(1)


def export_saved_run(path: Path, *, verify: bool = False, dry_run: bool = False) -> str:
    """Build traces from the saved canonical result. Return a summary without payloads."""
    run_name = path.name if path.is_dir() else path.parent.name
    traces = list(_trace_events(Results.load(path), run_name))
    counts = Counter(event["type"] for trace in traces for event in trace)
    summary = (
        f"{len(traces)} traces, {counts['generation-create']} model generations, "
        f"{counts['span-create']} spans, {counts['score-create']} native scores"
    )
    if dry_run:
        return f"Prepared {summary}."
    if not traces:
        raise ExportError("The saved result contains no simulations.")
    with _client() as client:
        project = _project_link(client)
        for trace in traces:
            _ingest(client, trace)
        if verify:
            _verify(client, traces)
    status = "Verified" if verify else "Accepted"
    session_id = traces[0][0]["body"]["sessionId"]
    return f"{status} {summary}. {project}/sessions/{session_id}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path, nargs="?")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--verify", action="store_true", help="Read observations and scores back."
    )
    modes.add_argument(
        "--dry-run", action="store_true", help="Prepare traces without sending them."
    )
    modes.add_argument(
        "--check", action="store_true", help="Confirm local project authentication."
    )
    args = parser.parse_args()
    try:
        if args.check:
            with _client() as client:
                print("Authenticated to " + _project_link(client))
        elif args.result is not None:
            print(
                export_saved_run(args.result, verify=args.verify, dry_run=args.dry_run)
            )
        else:
            parser.error("provide a saved result or --check")
    except ExportError as exc:
        parser.exit(1, f"{exc}\n")
    except (OSError, ValueError):
        parser.exit(1, "Could not read or validate the saved τ-Banking result.\n")


if __name__ == "__main__":
    main()
