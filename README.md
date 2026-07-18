# vault-brain

Fully offline assistant over the Obsidian vault. Local embeddings + local model via Ollama — no cloud.

Status: planned, not started. Design: [docs/superpowers/specs/2026-07-18-vault-brain-design.md](docs/superpowers/specs/2026-07-18-vault-brain-design.md)

## Plan

1. `index.py` — chunk vault markdown by heading, embed with `nomic-embed-text`, store in SQLite + sqlite-vec, incremental via mtime
2. `ask.py` — embed question, top-k retrieve, answer with `gemma4:12b`, cite source notes
3. Quality pass — 10 real questions, tune chunk size / k
4. Optional — launchd auto-reindex

## Recommendations

- Runtime: Ollama (installed). Generation: `gemma4:12b` (7.6 GB, fits 16 GB RAM). Embeddings: `nomic-embed-text` (pull first)
- Do NOT use `qwen3.6` (23 GB) — swaps on 16 GB
- Vector store: `sqlite-vec` — no server, single file, stdlib sqlite3 compatible
- Skip `Templates/` when indexing (vault rule)
- Keep it two files; web UI only if daily use sticks
