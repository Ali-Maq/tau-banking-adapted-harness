# τ-Banking shell files and Claude skills

The `terminal_use` environment loads the 698 source JSON files from [`documents/`](../../data/tau2/domains/banking_knowledge/documents/). Python materializes them in the read-only shell as Markdown alongside a generated `INDEX.md`. The orchestrator forwards the shell command and receives its output. The simulation database and other tool state use their own interfaces. [Sandbox setup](../../src/tau2/domains/banking_knowledge/retrieval.py) · [Filename export](../../src/tau2/knowledge/sandbox_manager.py)

## Shell inventory

The catalog command below writes the shell inventory with file names, source paths, and skill assignments. The optional trace audit attaches the recorded shell commands and distinguishes command arguments, names in search results, and excerpts that match the source. The source corpus has 698 policy files. The sandbox adds the generated `INDEX.md`.

## Project skills

Each skill is an entrypoint with a searchable document catalog. The shared policy corpus supplies the routing and prerequisites. Use the linked product and procedure documents for the applicable details.

| Skill | Source documents |
| --- | ---: |
| [Banking operations](../../.claude/skills/banking-operations/SKILL.md) | 48 |
| [Personal deposits](../../.claude/skills/banking-personal-deposits/SKILL.md) | 199 |
| [Business deposits](../../.claude/skills/banking-business-deposits/SKILL.md) | 161 |
| [Personal credit](../../.claude/skills/banking-personal-credit/SKILL.md) | 110 |
| [Business credit](../../.claude/skills/banking-business-credit/SKILL.md) | 79 |
| [Everyone Pay](../../.claude/skills/banking-everyone-pay/SKILL.md) | 51 |
| [Buy now, pay later](../../.claude/skills/banking-bnpl/SKILL.md) | 48 |
| [Rho Bank Plus](../../.claude/skills/banking-membership/SKILL.md) | 2 |

## Validate

Use [`/run-tau-banking-skills`](../../.claude/skills/run-tau-banking-skills/SKILL.md) in Claude Code or run the commands below from the repository root. The catalog check uses only Python 3 and the checked-in policy corpus. The native shell check additionally uses the installed τ-Banking environment and its sandbox-runtime dependencies.

```sh
python3 docs/system-design/knowledge-graph/skill_catalog.py
UV_FROZEN=1 uv run --no-sync python docs/system-design/knowledge-graph/skill_catalog.py --live-shell
python3 docs/system-design/knowledge-graph/skill_catalog.py --audit-traces
```

Use `--write-references` when refreshing catalogs after a source corpus change. Keep trace evidence and evaluation files outside any agent-visible project. For SDK discovery, point `cwd` at an isolated project containing the allowed skills and policy data, set `setting_sources=["project"]`, and include `Skill` if setting an explicit tool list. Keep host file reads scoped to that project and route banking actions through the authorized banking toolkit. The existing Harbor benchmark adapter uses an isolated configuration with project discovery disabled. [Claude Agent SDK skill discovery](https://code.claude.com/docs/en/agent-sdk/skills) · [Harbor adapter](../../adapted-harness/harbor/live_trial.py)
