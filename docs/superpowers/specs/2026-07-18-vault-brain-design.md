# Vault Brain — Design

**Date:** 2026-07-18
**Goal:** Learning/fun. Fully offline assistant over the Obsidian vault (`/Users/sandeepparmar/Obsidian Vault/Sandeep`). Ask the life OS anything without cloud.

## Decision

Approach A: CLI-first local RAG. Chosen over a chat web UI (B — delays the interesting part) and an MCP server (C — dilutes the offline goal; cloud Claude already reads the vault).

## Hardware & runtime (verified 2026-07-18)

- Apple M2 Pro, 16 GB RAM
- Ollama installed at `/usr/local/bin/ollama`
- Generation model: `gemma4:12b` (7.6 GB, already pulled — good fit for 16 GB)
- Embedding model: `nomic-embed-text` via Ollama (pull required)
- **Avoid `qwen3.6:latest` (23 GB)** — swaps hard on 16 GB

## Architecture

Two entry points, one SQLite database. Python, stdlib + minimal deps (`sqlite-vec`, `requests` or `ollama` client).

### 1. Indexer (`index.py`)

- Walk vault for `*.md`, skipping `Templates/` (do-not-touch per vault manual)
- Chunk by markdown heading; keep frontmatter as chunk metadata
- Embed chunks via Ollama `nomic-embed-text`
- Store in SQLite + `sqlite-vec` virtual table: `(path, heading, mtime, text, embedding)`
- Incremental: compare file mtimes, re-embed only changed files

### 2. Query CLI (`ask.py`)

- `vault-brain "what did I decide about Arcvex GST?"`
- Embed question → top-k similarity search → stuff context → `gemma4:12b` → answer
- Cite source notes (path + heading) in output

### Data flow

```
vault/*.md → chunk → embed (nomic) → sqlite-vec
question → embed → top-k → prompt(gemma4:12b) → answer + sources
```

## Error handling

- Ollama not running: clear message, exit
- Empty retrieval: say "nothing relevant in vault", don't hallucinate
- Malformed frontmatter: skip metadata, index body anyway

## Testing / quality

- 10 real questions with known answers in the vault; check retrieval hits the right notes
- Tune chunk size and k from those results
- One `assert`-based self-check in indexer (chunking logic)

## Milestones

1. Indexer working, full vault indexed
2. Query CLI answering with sources
3. Quality pass on 10-question set
4. Optional: launchd job or `--watch` for auto-reindex

## Non-goals (YAGNI)

- Web UI (v2 if daily use sticks)
- Multi-model routing, streaming UI, chat history
- Cloud anything
