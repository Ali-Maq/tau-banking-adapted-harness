#!/usr/bin/env python3
"""Build or validate Claude skill catalogs and audit saved sandbox file evidence."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path

from build import ROOT, SIMULATIONS, SKILLS, build_graph, document_index

SKILL_ROOT = ROOT / ".claude/skills"
AUDIT_OUTPUT = SIMULATIONS / "knowledge-graph"
INDEX_FILE = "INDEX.md"
EVIDENCE_FIELDS = {
    "operand": "literal_argument_calls",
    "returned": "filename_response_calls",
    "content": "verified_excerpt_calls",
    "index": "index_reference_calls",
}


def reference_contents(skill, label, documents):
    """Build a lookup catalog using only titles and filenames from the corpus."""
    lines = [
        f"# {label} document catalog",
        "",
        "Search this catalog for the exact product and policy question. "
        "Use a listed Markdown filename in the banking knowledge shell or the "
        "corresponding source JSON when Claude SDK file reads are configured.",
    ]
    if skill == "operations":
        lines.extend(
            [
                "",
                "Apply the source policy's disclosure rules to customer-support material.",
            ]
        )
    families = defaultdict(list)
    for document in documents:
        families[document["family"]].append(document)
    for family, entries in sorted(families.items()):
        lines.extend(
            [
                "",
                f"## {family}",
                "",
                "| Policy | Banking shell file | Source file |",
                "| --- | --- | --- |",
            ]
        )
        for document in sorted(
            entries, key=lambda item: (item["title"].casefold(), item["id"])
        ):
            title = document["title"].replace("|", r"\|").replace("\n", " ")
            source = document["source"]
            lines.append(
                f"| {title} | `{document['file']}` | [JSON](<../../../../{source}>) |"
            )
    return "\n".join(lines) + "\n"


def catalogs(write=False):
    """Write catalog references or check them against the source corpus."""
    documents, _, _ = document_index()
    errors = []
    for skill, label, _ in SKILLS:
        folder = SKILL_ROOT / f"banking-{skill}"
        entrypoint = folder / "SKILL.md"
        reference = folder / "references/documents.md"
        assigned = [document for document in documents if document["skill"] == skill]
        expected = reference_contents(skill, label, assigned)
        if write:
            reference.parent.mkdir(parents=True, exist_ok=True)
            reference.write_text(expected, encoding="utf-8")
        else:
            if (
                not entrypoint.is_file()
                or "(references/documents.md)"
                not in entrypoint.read_text(encoding="utf-8")
            ):
                errors.append(
                    f"{entrypoint.relative_to(ROOT)} must link to the document catalog"
                )
            if (
                not reference.is_file()
                or reference.read_text(encoding="utf-8") != expected
            ):
                errors.append(f"{reference.relative_to(ROOT)} differs from the corpus")
        print(f"{folder.name}: {len(assigned)} source documents")
    if errors:
        raise SystemExit("\n".join(errors))
    print(
        f"{len(SKILLS)} catalogs cover {len(documents)} documents; the banking shell also generates {INDEX_FILE}."
    )


def check_live_shell():
    """Compare the catalog to the installed banking environment's shell tool."""
    from loguru import logger

    from tau2.data_model.message import ToolCall
    from tau2.domains.banking_knowledge.environment import get_environment

    _, filenames, _ = document_index()
    expected = set(filenames) | {INDEX_FILE}
    environment = get_environment(retrieval_variant="terminal_use")
    logger.disable("tau2.environment.environment")
    try:
        response = environment.get_response(
            ToolCall(
                id="skill-catalog-inventory",
                name="shell",
                arguments={"command": "ls -1A"},
            )
        )
        actual = set((response.content or "").splitlines())
        if response.error or actual != expected:
            raise SystemExit(
                f"Shell inventory does not match the catalog ({len(expected - actual)} missing, "
                f"{len(actual - expected)} unexpected; tool error={response.error})."
            )
    finally:
        environment.tools._sandbox.cleanup()
    print(f"Native banking shell returned all {len(actual)} expected files.")


def audit_traces(output):
    """List every visible KB file with evidence counts in the observed runs."""
    graph = build_graph()
    file_rows = {
        document["id"]: {
            "shell_file": document["file"],
            "source_json": document["source"],
            "title": document["title"],
            "family": document["family"],
            "candidate_skill": f"banking-{document['skill']}",
        }
        for document in graph["documents"]
    }
    file_rows[INDEX_FILE] = {
        "shell_file": INDEX_FILE,
        "source_json": "",
        "title": "Generated knowledge base index",
        "family": "Shell navigation",
        "candidate_skill": "",
    }
    observations = defaultdict(Counter)
    totals = defaultdict(Counter)
    run_labels = {run["id"]: run["label"] for run in graph["runs"]}
    for call in graph["calls"]:
        for document_id, evidence in call["links"]:
            observations[(document_id, call["run"])][evidence] += 1
            totals[document_id][evidence] += 1
        if call["index"]:
            observations[(INDEX_FILE, call["run"])]["index"] += 1
            totals[INDEX_FILE]["index"] += 1

    def evidence_columns(counts):
        return {
            column: counts[evidence] for evidence, column in EVIDENCE_FIELDS.items()
        }

    output.mkdir(parents=True, exist_ok=True)
    fields = (*file_rows[INDEX_FILE], *EVIDENCE_FIELDS.values())
    with (output / "shell-file-inventory.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for document_id, row in file_rows.items():
            writer.writerow({**row, **evidence_columns(totals[document_id])})
    with (output / "shell-file-evidence-by-run.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=("run", "run_label", *fields))
        writer.writeheader()
        for (document_id, run), counts in sorted(
            observations.items(), key=lambda entry: (entry[0][1], entry[0][0])
        ):
            writer.writerow(
                {
                    "run": run,
                    "run_label": run_labels[run],
                    **file_rows[document_id],
                    **evidence_columns(counts),
                }
            )
    print(
        f"Audited {len(file_rows)} shell files across {len(run_labels)} runs and {len(graph['calls'])} shell calls."
    )
    print(f"Trace audit CSVs: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--write-references",
        action="store_true",
        help="Refresh skill catalogs from the corpus",
    )
    modes.add_argument(
        "--audit-traces",
        action="store_true",
        help="Write developer-only evidence from saved runs",
    )
    modes.add_argument(
        "--live-shell",
        action="store_true",
        help="Compare the catalogs to the native shell inventory",
    )
    parser.add_argument("--audit-output", type=Path, default=AUDIT_OUTPUT)
    args = parser.parse_args()
    if args.audit_traces:
        audit_traces(args.audit_output)
    else:
        catalogs(write=args.write_references)
        if args.live_shell:
            check_live_shell()


if __name__ == "__main__":
    main()
