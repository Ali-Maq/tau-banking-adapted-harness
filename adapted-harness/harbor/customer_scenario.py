"""Apply Dev scenario adjustments consistently in live and replay."""

import tomllib
from pathlib import Path

from tau2.data_model.tasks import Task


def clarified_dev_scenario(task: Task) -> Task:
    with (
        Path(__file__)
        .with_name("dev_customer_scenario_overrides.toml")
        .open("rb") as source
    ):
        override = tomllib.load(source).get(task.id)
    if override is None:
        return task
    scenario = task.user_scenario
    instructions = scenario.instructions + "\n\n" + override["instructions"]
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
