"""Write verifier-side database differences for a graded Harbor banking job."""

import argparse
import json
from pathlib import Path
from typing import Any

from deepdiff import DeepDiff
from grade_trace import evaluation_setup

from tau2.data_model.simulation import Results, SimulationRun
from tau2.data_model.tasks import Task
from tau2.evaluator.evaluator_env import EnvironmentEvaluator
from tau2.registry import registry
from tau2.scripts.evaluate_trajectories import is_solo_mode

REPORTED_FIELDS = {
    "account_class",
    "account_type",
    "card_action",
    "card_design",
    "card_in_possession",
    "card_type",
    "closure_reason",
    "credit_limit",
    "current_balance",
    "customer_max_liability_amount",
    "delivery_fee",
    "delivery_option",
    "dispute_category",
    "disputed_amount",
    "issue_reason",
    "pin_compromised",
    "provisional_credit_amount",
    "provisional_credit_eligible",
    "provisional_credit_issued",
    "referred_account_type",
    "request_number",
    "rewards_earned",
    "status",
    "tool_name",
    "transaction_id",
    "transaction_type",
}


def summarize_value(field: str | int | None, value: Any) -> Any:
    if isinstance(value, dict):
        return {k: value[k] for k in sorted(value.keys() & REPORTED_FIELDS)}
    if field in REPORTED_FIELDS:
        return value
    return "[value omitted]"


def replay_difference(
    results: Results, simulation: SimulationRun, task: Task, trace_path: Path
) -> dict:
    make_environment = registry.get_env_constructor("banking_knowledge")
    task, env_kwargs = evaluation_setup(results, task, simulation, trace_path)
    environments = []

    def capture_environment(**kwargs):
        environment = make_environment(**kwargs)
        environments.append(environment)
        return environment

    reward = EnvironmentEvaluator.calculate_reward(
        environment_constructor=capture_environment,
        task=task,
        full_trajectory=simulation.messages,
        solo_mode=is_solo_mode(results),
        env_kwargs=env_kwargs,
    )
    if reward.db_check is None or reward.db_check.db_match:
        raise ValueError("Database mismatch did not reproduce")
    actual, reference = environments
    diff = DeepDiff(
        reference.tools.db.model_dump(),
        actual.tools.db.model_dump(),
        view="tree",
        threshold_to_diff_deeper=0,
    )
    differences = []
    for change, nodes in sorted(diff.items()):
        for node in sorted(nodes, key=lambda entry: entry.path()):
            parts = node.path(output_format="list")
            field = parts[-1] if parts else None
            item = {"change": change, "path": parts}
            if change != "dictionary_item_added":
                item["expected"] = summarize_value(field, node.t1)
            if change != "dictionary_item_removed":
                item["actual"] = summarize_value(field, node.t2)
            differences.append(item)
    return {
        "reward_basis": ["DB"],
        "banking_db_match": actual.get_db_hash() == reference.get_db_hash(),
        "customer_db_match": actual.get_user_db_hash() == reference.get_user_db_hash(),
        "difference_count": len(differences),
        "differences": differences[:100],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("job", type=Path)
    args = parser.parse_args()
    results = Results.model_validate_json(args.results.read_text(encoding="utf-8"))
    if results.info.environment_info.domain_name != "banking_knowledge":
        raise ValueError("Expected banking_knowledge results")
    tasks = {task.id: task for task in results.tasks}
    for grade_path in sorted(args.job.glob("task_*__*/verifier/tau-grade.json")):
        grade = json.loads(grade_path.read_text(encoding="utf-8"))
        if (
            "DB" not in (grade.get("reward_basis") or [])
            or grade.get("db_check", {}).get("db_match") is not False
        ):
            continue
        trace_path = grade_path.parent.parent / "agent/tau-trace.json"
        simulation = SimulationRun.model_validate_json(
            trace_path.read_text(encoding="utf-8")
        )
        evidence = replay_difference(
            results, simulation, tasks[simulation.task_id], trace_path
        )
        output = grade_path.with_name("tau-state-diff.json")
        output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(
            f"{simulation.task_id}: {evidence['difference_count']} database differences"
        )


if __name__ == "__main__":
    main()
