#!/usr/bin/env python3
"""Build a local, read-only graph from saved banking shell calls and the KB."""

import argparse
import csv
import json
import re
import shlex
from collections import Counter, defaultdict
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[3]
SIMULATIONS = ROOT / "data/simulations"
EVIDENCE = ROOT / "adapted-harness/evidence"
CORPUS = ROOT / "data/tau2/domains/banking_knowledge/documents"
TEST_RUN = "sdk-sonnet55-state-test-20261127"
LANGFUSE = {"baseUrl": "http://127.0.0.1:5198", "project": "tau-banking-a329da3a"}
LANGFUSE_RUNS = frozenset(
    {
        "coworking-smoke-20261127",
        "sdk-sonnet55-smoke-20261127",
        "sdk-sonnet55-state-081-20261127",
        "sdk-sonnet55-state-dev-20261127",
        TEST_RUN,
    }
)
SKILLS = (
    (
        "operations",
        "Customer and bank operations",
        "Shared bank policy, account servicing and customer support.",
    ),
    (
        "personal-deposits",
        "Personal checking and savings",
        "Consumer deposit accounts, eligibility, rates, fees and features.",
    ),
    (
        "business-deposits",
        "Business checking and savings",
        "Business deposit products, ownership, sweep arrangements and account terms.",
    ),
    (
        "personal-credit",
        "Personal credit cards",
        "Consumer credit card products, account servicing, rewards and card controls.",
    ),
    (
        "business-credit",
        "Business credit cards",
        "Business credit card products, terms, rewards and servicing.",
    ),
    (
        "everyone-pay",
        "Everyone Pay",
        "Peer payments, scheduling, split bills, limits and payment controls.",
    ),
    (
        "bnpl",
        "Buy now, pay later",
        "Plan eligibility, installment products and plan management.",
    ),
    ("membership", "Rho Bank Plus", "Membership benefits, terms and service."),
)
FAMILIES = {
    "bank_accounts": ("General bank accounts", "operations"),
    "customer_support": ("Customer support", "operations"),
    "checking_accounts": ("Checking accounts", "personal-deposits"),
    "savings_accounts": ("Savings accounts", "personal-deposits"),
    "business_checking_accounts": ("Business checking accounts", "business-deposits"),
    "business_savings_accounts": ("Business savings accounts", "business-deposits"),
    "credit_cards": ("Personal credit cards", "personal-credit"),
    "business_credit_cards": ("Business credit cards", "business-credit"),
    "everyone_pay": ("Everyone Pay", "everyone-pay"),
    "buy_now_pay_later": ("Buy now, pay later", "bnpl"),
    "personal_subscriptions": ("Personal subscriptions", "membership"),
}
RUN_LABELS = {
    "dev-sonnet55-terminal": "DEV · terminal baseline",
    "coworking-smoke-20261127": "SMOKE · original harness",
    "handoff-preflight-dev-014-081-087": "DEV · handoff policy rerun (3 tasks)",
    "sdk-sonnet55-smoke-20261127": "SMOKE · Sonnet 5.5 Agents SDK",
    "sdk-sonnet55-state-081-20261127": "DEV · state capture pilot (081)",
    "sdk-sonnet55-state-dev-20261127": "DEV · Sonnet 5.5 Agents SDK",
    TEST_RUN: "TEST · Sonnet 5.5 Agents SDK (full split)",
}
HARBOR_LABELS = {
    "claude-sdk-smoke": "SMOKE · Claude SDK",
    "openai-agents-sdk-smoke": "SMOKE · Agents SDK",
    "openai-agents-sdk-handoff-preflight-smoke": "SMOKE · Agents SDK with handoff policy",
    "openai-agents-sdk-handoff-preflight-dev": "DEV · Agents SDK with handoff policy",
}
FILE_NAME = r"doc_[\w.\-]+\.md"
FILENAME_TOKEN = re.compile(rf"(?<![\w.\-])({FILE_NAME})(?![\w.\-])")
LEADING_FILE = re.compile(rf"^\s*(?:\./|/kb/)?({FILE_NAME})(?=$|[\s:\-])")
FILE_HEADER = re.compile(
    rf"^\s*(?:[#=\-*]+\s+)(?:\./|/kb/)?({FILE_NAME})(?=$|[\s=#*:\-])"
)
INDEX_MATCH_LINE = re.compile(r"^\s*(?:\./)?(?:INDEX\.md[:-])?\d+[:-]")
INDEX = re.compile(r"(?<![\w.\-])INDEX\.md(?![\w.\-])")
SHELL_DOCUMENT_COMMANDS = frozenset(
    {"cat", "head", "tail", "sed", "awk", "grep", "rg", "wc", "ls"}
)
PUNCTUATION = frozenset("|&;()\n")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sandbox_name(document_id):
    # The flat Markdown projection made by SandboxManager._sanitize_filename().
    name = document_id.replace("/", "_").replace("\\", "_").replace("..", "_")
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in name)[:255] + ".md"


def document_index():
    documents = []
    content_signatures = defaultdict(list)
    for path in sorted(CORPUS.glob("*.json")):
        document = read_json(path)
        document_id = document["id"]
        content_signatures[f"# {document['title']}"].append(
            (document_id, document["content"][:80])
        )
        family, skill = next(
            value
            for prefix, value in FAMILIES.items()
            if document_id.startswith(f"doc_{prefix}_")
        )
        documents.append(
            {
                "id": document_id,
                "title": document["title"],
                "file": sandbox_name(document_id),
                "source": str(path.relative_to(ROOT)),
                "family": family,
                "skill": skill,
            }
        )
    filenames = {document["file"]: document["id"] for document in documents}
    if len(filenames) != len(documents):
        raise ValueError("The shell filename projection has a collision")
    return documents, filenames, content_signatures


def command_segments(command):
    lexer = shlex.shlex(
        command, posix=True, punctuation_chars="".join(sorted(PUNCTUATION))
    )
    lexer.whitespace_split = True
    lexer.whitespace = " \t\r"
    try:
        tokens = list(lexer)
    except ValueError:
        return
    segment = []
    for token in tokens:
        if token and set(token) <= PUNCTUATION:
            if segment:
                yield segment
            segment = []
        else:
            segment.append(token)
    if segment:
        yield segment


def file_operands(program, arguments):
    """Recognize literal file operands without expanding globs or substitutions."""
    pending_values = 0
    use_flags = True
    has_expression = False
    for token in arguments:
        if pending_values:
            pending_values -= 1
            continue
        if use_flags and token == "--":
            use_flags = False
            continue
        if use_flags and token.startswith("-"):
            if program in {"grep", "rg"}:
                if token in {
                    "--exclude",
                    "--include",
                    "--exclude-dir",
                    "--max-count",
                    "--glob",
                }:
                    pending_values = 1
                elif token in {"-e", "--regexp", "-f", "--file"} or re.fullmatch(
                    r"-[A-Za-z]*[ef]", token
                ):
                    has_expression = True
                    pending_values = 1
                elif token.startswith(("-e", "-f", "--regexp=", "--file=")):
                    has_expression = True
                elif token in {
                    "-A",
                    "-B",
                    "-C",
                    "-m",
                    "--after-context",
                    "--before-context",
                    "--context",
                }:
                    pending_values = 1
            elif program in {"head", "tail"} and token in {
                "-n",
                "-c",
                "--lines",
                "--bytes",
            }:
                pending_values = 1
            elif program in {"sed", "awk"} and token in {
                "-e",
                "-f",
                "--expression",
                "--file",
            }:
                has_expression = True
                pending_values = 1
            continue
        if program in {"grep", "rg", "sed", "awk"} and not has_expression:
            has_expression = True
            continue
        yield token.removeprefix("./").removeprefix("/kb/")


def returned_content(output, content_signatures):
    documents = set()
    offset = 0
    for line in output.splitlines(keepends=True):
        offset += len(line)
        signatures = content_signatures.get(line.rstrip("\r\n"), ())
        matches = [
            document_id
            for document_id, prefix in signatures
            if prefix.strip() and output.startswith("\n" + prefix, offset)
        ]
        if len(matches) == 1:
            documents.add(matches[0])
    return documents


def links_from_call(command, output, filenames, content_signatures, reads_index):
    operands = set()
    for program, *arguments in command_segments(command):
        if program in SHELL_DOCUMENT_COMMANDS:
            operands.update(
                filenames[file]
                for file in file_operands(program, arguments)
                if file in filenames
            )
    returned = set()
    for line in output.splitlines():
        match = LEADING_FILE.match(line) or FILE_HEADER.match(line)
        if match:
            # Count the structural filename, not every name in a grep excerpt.
            if match[1] in filenames:
                returned.add(filenames[match[1]])
        elif reads_index and INDEX_MATCH_LINE.match(line):
            # A numbered/path-prefixed index match is returned as search evidence.
            # Unnumbered INDEX.md inventory lines have no document edges.
            returned.update(
                filenames[file]
                for file in FILENAME_TOKEN.findall(line)
                if file in filenames
            )
    return [
        [doc, evidence]
        for evidence, documents in (
            ("operand", operands),
            ("returned", returned),
            ("content", returned_content(output, content_signatures)),
        )
        for doc in sorted(documents)
    ]


def langfuse_id(*parts):
    return str(uuid5(NAMESPACE_URL, json.dumps(parts, separators=(",", ":"))))


def shell_response_status(response):
    if response is None:
        return "missing response"
    content = (response.get("content") or "").strip()
    if response.get("error") or content.startswith(
        ("Error", "Command failed with exit code")
    ):
        return "error"
    if content == "No matches found.":
        return "no matches"
    if content in {"", "(no output)"}:
        return "no output"
    return "output"


def messages_in(simulation):
    for message in simulation["messages"]:
        yield message
        yield from message.get("tool_messages") or []


def simulation_calls(simulation, run_id, source, filenames, content_signatures):
    trace = simulation["id"]
    pending = {}
    calls = []
    for message in messages_in(simulation):
        if message.get("role") == "tool":
            request = pending.pop((message.get("requestor"), message["id"]), None)
            if request is not None:
                request["commandStatus"] = shell_response_status(message)
                if request["commandStatus"] == "output":
                    request["links"] = links_from_call(
                        request["command"],
                        message.get("content") or "",
                        filenames,
                        content_signatures,
                        request["index"],
                    )
        for call in message.get("tool_calls") or []:
            if call["name"] != "shell":
                continue
            command = call["arguments"]["command"]
            reads_index = bool(INDEX.search(command))
            request = {
                "id": call["id"],
                "run": run_id,
                "task": simulation["task_id"],
                "trace": trace,
                "turn": message.get("turn_idx"),
                "command": command,
                "commandStatus": "missing response",
                "requestor": call.get("requestor"),
                "links": links_from_call(
                    command, "", filenames, content_signatures, reads_index
                ),
                "index": reads_index,
                "source": source,
            }
            if run_id in LANGFUSE_RUNS:
                request["langfuseTrace"] = langfuse_id(
                    "tau2", "banking_knowledge", trace
                )
            pending[(request["requestor"], call["id"])] = request
            calls.append(request)
    return calls


def source_groups():
    baseline = ROOT / "adapted-harness/baseline"
    paths = sorted(baseline.glob("*/results.json")) + sorted(
        SIMULATIONS.glob("*/results.json")
    )
    for path in paths:
        results = read_json(path)
        if (
            results.get("info", {}).get("environment_info", {}).get("domain_name")
            != "banking_knowledge"
        ):
            continue
        run_id = path.parent.name
        session_id = (
            langfuse_id("tau2", "banking_knowledge", run_id, results["timestamp"])
            if run_id in LANGFUSE_RUNS
            else None
        )
        yield (
            run_id,
            RUN_LABELS.get(run_id, run_id),
            path,
            False,
            session_id,
            [(path, simulation) for simulation in results["simulations"]],
        )
    for job in sorted((SIMULATIONS / "harbor-replay/jobs").glob("tau-banking-*")):
        traces = sorted(job.glob("*/agent/tau-trace.json"))
        if not traces:
            continue
        metadata = read_json(job / "result.json")
        partial = (
            not metadata.get("finished_at") or len(traces) < metadata["n_total_trials"]
        )
        name, _, time, _ = job.name.removeprefix("tau-banking-").rsplit("-", maxsplit=3)
        label = f"Harbor · {HARBOR_LABELS.get(name, name)} · {time[:2]}:{time[2:4]}:{time[4:]}"
        yield (
            job.name,
            label,
            job,
            partial,
            None,
            [(path, read_json(path)) for path in traces],
        )
    for folder, pattern in (("local", "*/tau-trace.json"), ("harbor", "*/agent/tau-trace.json")):
        for run in sorted((EVIDENCE / folder).glob("*")):
            traces = sorted(run.glob(pattern))
            if not traces:
                continue
            metadata = run / "result.json"
            partial = metadata.is_file() and len(traces) < read_json(metadata)["n_total_trials"]
            yield (
                run.name,
                RUN_LABELS.get(run.name, run.name),
                run,
                partial,
                None,
                [(path, read_json(path)) for path in traces],
            )


def build_graph():
    documents, filenames, content_signatures = document_index()
    seen_traces = set()
    runs, calls = [], []
    for run_id, label, path, partial, session_id, entries in source_groups():
        simulations = 0
        for source, simulation in entries:
            if simulation["id"] in seen_traces:
                continue
            seen_traces.add(simulation["id"])
            simulations += 1
            calls.extend(
                simulation_calls(
                    simulation,
                    run_id,
                    str(source.relative_to(ROOT)),
                    filenames,
                    content_signatures,
                )
            )
        if simulations:
            runs.append(
                {
                    "id": run_id,
                    "label": label,
                    "simulations": simulations,
                    "source": str(path.relative_to(ROOT)),
                    "partial": partial,
                    "session": session_id,
                }
            )
    return {
        "documents": documents,
        "skills": [
            {"id": identifier, "label": label, "description": description}
            for identifier, label, description in SKILLS
        ],
        "runs": runs,
        "calls": calls,
        "langfuse": LANGFUSE,
    }


def write_outputs(graph, output):
    output.mkdir(parents=True, exist_ok=True)
    skills = {skill["id"]: skill["label"] for skill in graph["skills"]}
    graph_json = json.dumps(graph, ensure_ascii=False, separators=(",", ":"))
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    marker = "<!-- GRAPH_DATA -->"
    if template.count(marker) != 1:
        raise ValueError("The viewer must contain one graph data placeholder")
    script = (
        '<script id="graph-data" type="application/json">'
        + graph_json.replace("<", "\\u003c")
        + "</script>"
    )
    (output / "index.html").write_text(
        template.replace(marker, script), encoding="utf-8"
    )
    (output / "graph-data.json").write_text(graph_json + "\n", encoding="utf-8")
    with (output / "shell-commands.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        fields = (
            "run",
            "task",
            "trace",
            "turn",
            "id",
            "requestor",
            "commandStatus",
            "command",
            "index",
            "source",
            "langfuseTrace",
        )
        ledger = csv.DictWriter(
            handle,
            fieldnames=(
                *fields,
                "literal_document_ids",
                "returned_document_ids",
                "content_document_ids",
            ),
        )
        ledger.writeheader()
        for call in graph["calls"]:
            row = {field: call.get(field) for field in fields}
            row["literal_document_ids"] = " ".join(
                doc for doc, evidence in call["links"] if evidence == "operand"
            )
            row["returned_document_ids"] = " ".join(
                doc for doc, evidence in call["links"] if evidence == "returned"
            )
            row["content_document_ids"] = " ".join(
                doc for doc, evidence in call["links"] if evidence == "content"
            )
            ledger.writerow(row)
    with (output / "document-skills.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        manifest = csv.DictWriter(
            handle,
            fieldnames=(
                "id",
                "title",
                "file",
                "source",
                "family",
                "skill",
                "skill_label",
            ),
        )
        manifest.writeheader()
        for document in graph["documents"]:
            manifest.writerow({**document, "skill_label": skills[document["skill"]]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SIMULATIONS / "knowledge-graph")
    args = parser.parse_args()
    graph = build_graph()
    write_outputs(graph, args.output)
    counts = Counter(call["run"] for call in graph["calls"])
    for run in graph["runs"]:
        print(
            f"{run['label']}: {run['simulations']} trials, {counts[run['id']]} shell calls"
        )
    print(
        f"Wrote {len(graph['calls'])} shell calls and {len(graph['documents'])} document assignments to {args.output}"
    )


if __name__ == "__main__":
    main()
