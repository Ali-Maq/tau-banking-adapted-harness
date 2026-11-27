"""Apply Dev scenario adjustments consistently in live and replay."""

import tomllib
from pathlib import Path

from tau2.data_model.tasks import Task

SCENARIO_REVISIONS = (
    ("dev-scenario-v2", "followup_instructions"),
    ("dev-scenario-v3", "statement_timing_instructions"),
)


def _scenario_override(task_id: str) -> dict:
    with (
        Path(__file__)
        .with_name("dev_customer_scenario_overrides.toml")
        .open("rb") as source
    ):
        return tomllib.load(source).get(task_id, {})


def scenario_profile(task_id: str) -> str | None:
    override = _scenario_override(task_id)
    return next(
        (
            profile
            for profile, field in reversed(SCENARIO_REVISIONS)
            if field in override
        ),
        None,
    )


def clarified_dev_scenario(task: Task, profile: str | None = None) -> Task:
    override = _scenario_override(task.id)
    additions = [override["instructions"]] if "instructions" in override else []
    if profile is not None:
        for revision, field in SCENARIO_REVISIONS:
            if field in override:
                additions.append(override[field])
                if revision == profile:
                    break
        else:
            raise ValueError(f"Unknown scenario profile for {task.id}: {profile}")
    if not additions:
        return task
    scenario = task.user_scenario
    instructions = "\n\n".join([scenario.instructions, *additions])
    updates = {
        "user_scenario": scenario.model_copy(update={"instructions": instructions})
    }
    if starting_rewards := override.get("starting_rewards"):
        state = task.initial_state
        if state is None or state.initialization_data is None:
            raise ValueError(f"Expected a starting database for {task.id}")
        data = state.initialization_data
        agent_data = {
            **(data.agent_data or {}),
            "credit_card_transaction_history": {
                "data": {
                    transaction_id: {"rewards_earned": rewards}
                    for transaction_id, rewards in starting_rewards.items()
                }
            },
        }
        updates["initial_state"] = state.model_copy(
            update={
                "initialization_data": data.model_copy(
                    update={"agent_data": agent_data}
                )
            }
        )
    return task.model_copy(update=updates)
