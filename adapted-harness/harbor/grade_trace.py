"""Run the native τ-Banking evaluator on a saved action and DB trace."""

import argparse
import json
from pathlib import Path

from customer_scenario import clarified_dev_scenario
from dev_reference import revised_reference

from tau2.data_model.simulation import Results, SimulationRun
from tau2.data_model.tasks import RewardType, Task
from tau2.evaluator.evaluator import EvaluationType, evaluate_simulation
from tau2.multilingual.runtime import resolve_task
from tau2.orchestrator.modes import CommunicationMode
from tau2.runner.build import _derive_read_log_allowlist
from tau2.scripts.evaluate_trajectories import (
    _build_eval_env_kwargs,
    _recorded_language,
    get_communication_mode,
    is_solo_mode,
)


def evaluation_setup(
    results: Results, task: Task, simulation: SimulationRun, trace_path: Path
) -> tuple[Task, dict]:
    """Resolve the exact simulator binding while preserving graded task actions."""
    loaded_language = _recorded_language(results)
    manifest = trace_path.with_name("banking-live-config.json")
    run_config = (
        json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
    )
    if run_config.get("customer_scenario_adjusted"):
        clarified = clarified_dev_scenario(
            task, run_config.get("customer_scenario_profile")
        )
        if clarified is task:
            raise ValueError(
                "Trace claims a simulator adjustment without a configured clarification"
            )
        task = clarified
        if loaded_language is not None:
            context = resolve_task(loaded_language, task, results.info.seed or 0)
            contexts = {**results.info.language_tasks, task.id: context}
            results = results.model_copy(
                update={
                    "info": results.info.model_copy(update={"language_tasks": contexts})
                }
            )

    env_kwargs = (
        _build_eval_env_kwargs(
            results, task, simulation, loaded_language=loaded_language
        )
        or {}
    )
    if profile := run_config.get("reference_profile"):
        task = revised_reference(task, profile)
        env_kwargs["task"] = task
        env_kwargs["read_log_allowlist"] = _derive_read_log_allowlist(task)
    return task, env_kwargs


def grade(results_path: Path, task_id: str, trace_path: Path) -> dict:
    """Load grading criteria from the original run and recompute the reward."""
    results = Results.model_validate_json(results_path.read_text(encoding="utf-8"))
    simulation = SimulationRun.model_validate_json(
        trace_path.read_text(encoding="utf-8")
    )
    domain = results.info.environment_info.domain_name
    if domain != "banking_knowledge" or simulation.task_id != task_id:
        raise ValueError("Trace does not match the requested banking task")
    task = next(task for task in results.tasks if task.id == task_id)
    criteria = task.evaluation_criteria
    if (
        not criteria
        or not criteria.reward_basis
        or set(criteria.reward_basis)
        - {
            RewardType.DB,
            RewardType.ACTION,
        }
    ):
        raise ValueError("Saved replay supports deterministic DB and action tasks")
    mode = get_communication_mode(results, simulation)
    if mode != CommunicationMode.HALF_DUPLEX or not simulation.messages:
        raise ValueError("Expected a recorded text simulation")
    task, env_kwargs = evaluation_setup(results, task, simulation, trace_path)
    reward = evaluate_simulation(
        simulation=simulation,
        task=task,
        domain=domain,
        mode=mode,
        evaluation_type=EvaluationType.ALL,
        solo_mode=is_solo_mode(results),
        env_kwargs=env_kwargs,
        communicate_scoring=results.info.effective_communicate_scoring,
    )
    return reward.model_dump(mode="json", exclude_none=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("task_id")
    parser.add_argument("trace", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(grade(args.results, args.task_id, args.trace), indent=2) + "\n",
        encoding="utf-8",
    )
