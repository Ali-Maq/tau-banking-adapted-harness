"""Run τ-Banking tasks as saved-trace or live agent SDK Harbor trials."""

import argparse
import json
import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

ADAPTER_DIR = Path(__file__).resolve().parent
REPO = ADAPTER_DIR.parents[1]
OUTPUT_ROOT = REPO / "data" / "simulations" / "harbor-replay"
TASK_CONFIG = """\
schema_version = "1.0"

[environment]
docker_image = "busybox:1.37.0"
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path, help="Original τ-Banking results.json")
    parser.add_argument("task_ids", nargs="*")
    parser.add_argument(
        "--split",
        choices=("smoke", "dev"),
        help="Run all or selected tasks in the named split",
    )
    parser.add_argument("--n-concurrent", type=int, help="Max parallel Harbor trials")
    parser.add_argument("--harbor", default=os.environ.get("HARBOR_BIN", "harbor"))
    parser.add_argument("--tau-python", type=Path, default=REPO / ".venv/bin/python")
    parser.add_argument(
        "--live", action="store_true", help="Run live (Claude Agent SDK by default)"
    )
    parser.add_argument(
        "--openai-agents-python",
        type=Path,
        help="With --live, run both roles through this OpenAI Agents SDK Python",
    )
    parser.add_argument(
        "--handoff-preflight",
        action="store_true",
        help="Use the banking handoff preflight policy with terminal retrieval",
    )
    args = parser.parse_args()

    if args.n_concurrent is not None and args.n_concurrent < 1:
        parser.error("--n-concurrent must be at least 1")
    if args.split:
        split_ids = (
            (ADAPTER_DIR.parent / "splits" / f"{args.split}.txt")
            .read_text(encoding="utf-8")
            .split()
        )
        if set(args.task_ids) - set(split_ids):
            parser.error(f"Explicit task IDs must belong to the {args.split} split")
        args.task_ids = args.task_ids or split_ids
    elif not args.task_ids:
        args.task_ids = ["task_072", "task_014"]

    harbor = shutil.which(args.harbor)
    if not harbor or not args.tau_python.is_file():
        parser.error("Provide the Harbor executable and the installed τ-Banking Python")
    if args.openai_agents_python is not None and (
        not args.live or not args.openai_agents_python.is_file()
    ):
        parser.error(
            "--openai-agents-python requires --live and an installed SDK Python"
        )
    if len(set(args.task_ids)) != len(args.task_ids) or any(
        not re.fullmatch(r"task_\d+", task_id) for task_id in args.task_ids
    ):
        parser.error("Provide distinct τ-Banking task IDs, such as task_072")
    results_path = args.results.resolve(strict=True)
    recorded = json.loads(results_path.read_text(encoding="utf-8"))
    if args.handoff_preflight and (
        not args.live or recorded["info"]["retrieval_config"] != "terminal_use"
    ):
        parser.error("--handoff-preflight requires a live terminal_use baseline")
    for task_id in args.task_ids:
        matches = [row for row in recorded["simulations"] if row["task_id"] == task_id]
        if len(matches) != 1 or not matches[0]["messages"] or matches[0].get("ticks"):
            parser.error(f"{task_id} must have exactly one saved text trial")

    mode = "claude-sdk" if args.live else "saved"
    if args.openai_agents_python is not None:
        mode = "openai-agents-sdk"
    if args.handoff_preflight:
        mode += "-handoff-preflight"
    split_label = args.split or "smoke"
    if args.split and set(args.task_ids) != set(split_ids):
        split_label += "-targeted"
    job_name = f"tau-banking-{mode}-{split_label}-" + datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f"
    )
    dataset = OUTPUT_ROOT / "datasets" / job_name
    jobs = OUTPUT_ROOT / "jobs"
    for task_id in args.task_ids:
        task_dir = dataset / task_id
        (task_dir / "tests").mkdir(parents=True)
        (task_dir / "instruction.md").write_text(task_id + "\n", encoding="utf-8")
        config = TASK_CONFIG
        if args.live:
            config += "\n[agent]\ntimeout_sec = 900\n"
        (task_dir / "task.toml").write_text(config, encoding="utf-8")
        (task_dir / "tests" / "test.sh").write_text(
            '#!/bin/sh\necho "Use the TauBankingVerifier replay adapter." >&2\nexit 1\n',
            encoding="utf-8",
        )

    print(f"Harbor job: {jobs / job_name}", flush=True)
    agent_args = ["--agent", "replay_adapter:SavedTraceAgent"]
    if args.live:
        agent_class = (
            "OpenAiSdkLiveAgent"
            if args.openai_agents_python is not None
            else "ClaudeSdkLiveAgent"
        )
        agent_args = [
            "--agent",
            f"replay_adapter:{agent_class}",
            "--agent-kwarg",
            f"tau_python={args.tau_python.absolute()}",
        ]
        if args.openai_agents_python is not None:
            agent_args += [
                "--agent-kwarg",
                f"openai_agents_python={args.openai_agents_python.absolute()}",
            ]
        if args.handoff_preflight:
            agent_args += ["--agent-kwarg", "handoff_preflight=true"]
    concurrency_args = (
        ["--n-concurrent", str(args.n_concurrent)]
        if args.n_concurrent is not None
        else []
    )
    subprocess.run(
        [
            str(Path(harbor).absolute()),
            "run",
            "-p",
            str(dataset),
            *concurrency_args,
            *agent_args,
            "--agent-kwarg",
            f"results_path={results_path}",
            "--verifier",
            "replay_adapter:TauBankingVerifier",
            "--verifier-kwarg",
            f"results_path={results_path}",
            "--verifier-kwarg",
            f"tau_python={args.tau_python.absolute()}",
            "--jobs-dir",
            str(jobs),
            "--job-name",
            job_name,
            "--ek",
            "auto_mounting=true",
        ],
        cwd=OUTPUT_ROOT,
        env={
            **os.environ,
            "PYTHONPATH": str(ADAPTER_DIR),
            "PYTHONDONTWRITEBYTECODE": "1",
            "HARBOR_TELEMETRY": "0",
        },
        check=True,
    )


if __name__ == "__main__":
    main()
