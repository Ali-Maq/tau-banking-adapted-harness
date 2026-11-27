---
name: run-tau-banking-skills
description: Run the local τ-Banking skill catalog check when asked to verify the project skills or their source document coverage.
disable-model-invocation: true
---

# Run the τ-Banking skill catalog check

From the repository root, run this command with Python 3.

```sh
python3 docs/system-design/knowledge-graph/skill_catalog.py
```

The check compares each skill catalog with the source corpus. On success it reports eight catalogs covering 698 documents and identifies `INDEX.md` as a generated shell file. It uses the Python standard library and requires no API credentials.
