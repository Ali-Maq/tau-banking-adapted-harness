# τ-Banking shell and knowledge graph

Build the graph from the repository root and serve it locally.

```sh
python3 docs/system-design/knowledge-graph/build.py
python3 -m http.server 5199 --bind 127.0.0.1 --directory data/simulations/knowledge-graph
```

Open [the graph](http://127.0.0.1:5199/) and select a skill or file to see its shell commands. A fresh clone uses the published Smoke and Dev traces. Local runs are included when available. The build writes a shell command CSV, a document-to-skill CSV, and the graph data under the ignored `data/simulations/knowledge-graph` directory.

## Reading the evidence

- **Literal path** comes from a recognized file operand in a command. Compound commands can contain more than one operand and a path may fail to open.
- **Returned filename** comes from a path-shaped line, search result or filename header in the response. This includes file listings. A full `INDEX.md` inventory does not generate document edges.
- **Returned content** matches an exported Markdown heading and the opening text of a unique document. It can identify content from a compound command even when the output has no path prefix. Excerpts that miss the heading or opening text may have filename evidence only.

The exporter reads saved tool requests and responses. It does not rerun commands or reconstruct wildcard and loop execution. It keeps one record per shell request, including errors and commands without a document match. The source census includes native banking results, the bundled baseline and unique Harbor banking traces available at build time. Mirrored artifacts are deduplicated by simulation ID. A Harbor job with missing trial artifacts is marked partial. Rerun the build to pick up newly saved trials.

## Skill groups

The eight candidate skill groups cover every knowledge-base file. They derive from corpus filename families and document scope. Use the original policy files for procedures and values, and validate candidate skills on DEV or independently written fixtures. The graph is a human review artifact. Keep TEST commands, tool choices and trace-derived examples outside agent prompts, skills and fixtures to preserve the held-out split.

| Candidate skill | Files | Source coverage |
| --- | ---: | --- |
| Customer and bank operations | 48 | Shared bank account policies and customer support |
| Personal checking and savings | 199 | Personal checking and savings products |
| Business checking and savings | 161 | Business checking and savings products |
| Personal credit cards | 110 | Personal card products, rewards and servicing |
| Business credit cards | 79 | Business card products, rewards and servicing |
| Everyone Pay | 51 | Peer and scheduled payments, split bills and payment controls |
| Buy now, pay later | 48 | Installment plans, eligibility and servicing |
| Rho Bank Plus | 2 | Membership terms and service |

The customer-support family includes a restricted policy file. Preserve the source's access rules if the partition becomes an agent-facing skill.
