"""Export the benchmark dialogue, tool traces, and grades for review on GitHub."""

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIMULATIONS = ROOT / "data/simulations"
LOCAL_RUNS = (
    "coworking-smoke-20261127",
    "handoff-preflight-dev-014-081-087",
    "sdk-sonnet55-smoke-20261127",
    "sdk-sonnet55-state-081-20261127",
    "sdk-sonnet55-state-dev-20261127",
)
TRIAL_FILES = (
    "agent/trajectory.json",
    "agent/tau-trace.json",
    "agent/banking-live-config.json",
    "agent/banking-tools.json",
    "agent/customer-tools.json",
    "agent/banking-tool-trace.json",
    "agent/customer-tool-trace.json",
    "agent/tool-hooks.jsonl",
    "verifier/tau-grade.json",
    "verifier/tau-state-diff.json",
    "analysis.json",
)
RESULT_FIELDS = (
    "id",
    "task_name",
    "trial_name",
    "agent_info",
    "verifier_result",
    "reward_valid",
    "started_at",
    "finished_at",
    "n_total_trials",
    "stats",
    "exception_info",
)
PRIVATE_FIELDS = {
    "address",
    "billing_address",
    "date_of_birth",
    "dob",
    "email",
    "email_address",
    "home_address",
    "phone",
    "phone_number",
    "shipping_address",
    "ssn",
}
REDACTIONS = (
    (r"https?://share\.1password\.com/[^\s\"'<>]+", "[secret-share URL]"),
    (
        r"(?i)\b(?:sk-ant-|sk-proj-|sk-|gh[pousr]_|github_pat_|sk-lf-|AKIA)[\w-]{16,}",
        "[credential]",
    ),
    (r"(?i)(?<=Bearer )[\w.-]{16,}", "[credential]"),
    (
        r"(?i)https?://(?:www\.)?rhobank\.com/[^\s\"'<>]*(?:referral|refer)[^\s\"'<>]*",
        "[simulated referral URL]",
    ),
    (r"(?i)\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", "[email]"),
    (
        r"(?<![\w.-])(?:\+1[-. ]?)?\(?[2-9]\d{2}\)?[-. ]\d{3}[-. ]\d{4}(?![\w.-])",
        "[phone]",
    ),
    (
        r"(?im)\b(date of birth|date_of_birth|DOB)(?:\s*[:=]\s*| is )\d{1,2}/\d{1,2}/\d{4}",
        r"\1: [date of birth]",
    ),
    (
        r"(?im)\b(?:home |mailing |shipping )?address\s*:\s*\d[^\r\n|]+",
        "Address: [redacted]",
    ),
    (
        r"\b\d{1,6} [A-Z][\w.' -]*? (?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Drive|Dr\.?|Boulevard|Blvd\.?|Lane|Ln\.?|Way|Court|Ct\.?),? [A-Z][\w .'-]*, [A-Z]{2} \d{5}(?:-\d{4})?\b",
        "[address]",
    ),
    (r"/Users/[^/\s]+/Desktop/collective/tau-banking-adapted-harness", "[repo]"),
    (r"/Users/[^/\s]+/Desktop/Alterra Lab Assignment/harbor", "[harbor]"),
    (r"(?:/private)?/var/folders/[^\s\"'<>]+", "[temporary path]"),
    (r"/Users/[^/\s]+", "[home]"),
)


def redact(text: str) -> str:
    for pattern, replacement in REDACTIONS:
        text = re.sub(pattern, replacement, text)
    return text


def sanitize(value, key: str = ""):
    if isinstance(value, dict):
        return {
            redact(k): sanitize(v, k)
            for k, v in value.items()
            if k not in {"raw_data", "exception_traceback", "provider_session_id"}
        }
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    if not isinstance(value, str):
        return value
    if key.casefold() in PRIVATE_FIELDS:
        return "[redacted]"
    if key == "arguments" and value.lstrip().startswith("{"):
        try:
            parsed = json.loads(value)
        except ValueError:
            pass
        else:
            clean = sanitize(parsed)
            return value if clean == parsed else json.dumps(clean, ensure_ascii=False)
    return redact(value)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(sanitize(value), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def copy_structured(source: Path, target: Path) -> None:
    if source.suffix == ".jsonl":
        records = [
            json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()
        ]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "".join(
                json.dumps(sanitize(row), ensure_ascii=False) + "\n" for row in records
            ),
            encoding="utf-8",
        )
    else:
        write_json(target, read_json(source))


def export_harbor(output: Path) -> None:
    for job in sorted((SIMULATIONS / "harbor-replay/jobs").iterdir()):
        if not job.is_dir() or not (job / "result.json").is_file():
            continue
        job_result = read_json(job / "result.json")
        if not job_result.get("finished_at"):
            continue
        target = output / "harbor" / job.name
        for entry in sorted(job.glob("*/result.json")):
            trial = read_json(entry)
            if entry.parent.name.startswith("task_"):
                trial_output = target / entry.parent.name
                fields = {key: trial[key] for key in RESULT_FIELDS if key in trial}
                write_json(trial_output / "result.json", fields)
                for filename in TRIAL_FILES:
                    artifact = entry.parent / filename
                    if artifact.is_file():
                        copy_structured(artifact, trial_output / filename)
            elif entry.parent.name.startswith("analyze-"):
                fields = {key: trial[key] for key in RESULT_FIELDS if key in trial}
                write_json(target / "validation" / f"{entry.parent.name}.json", fields)
        write_json(target / "result.json", job_result)
        if (job / "analysis.json").is_file():
            copy_structured(job / "analysis.json", target / "analysis.json")


def export_local(output: Path) -> None:
    for name in LOCAL_RUNS:
        source = SIMULATIONS / name
        if not (source / "results.json").is_file():
            continue
        saved = read_json(source / "results.json")
        target = output / "local" / name
        for run in saved["simulations"]:
            task = target / run["task_id"]
            write_json(task / "tau-trace.json", run)
            trace = source / "state" / f"{run['id']}.jsonl"
            if trace.is_file():
                copy_structured(trace, task / "state.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    export_harbor(args.output)
    export_local(args.output)


if __name__ == "__main__":
    main()
