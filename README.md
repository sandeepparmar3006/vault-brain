# vault-brain

Fully offline RAG assistant over an Obsidian vault. Local embeddings + local model via Ollama — no cloud, nothing leaves your machine.

## Setup

1. Install [Ollama](https://ollama.com), then pull the models:
   ```
   ollama pull nomic-embed-text
   ollama pull qwen3:8b
   ```
   `qwen3:8b` is the default generation model, run with thinking off (see Recommendations for alternatives/sizing). Any Ollama chat model works via `VAULT_BRAIN_MODEL`.
2. Clone this repo, create a venv, install deps:
   ```
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Set your vault path and index it:
   ```
   VAULT_BRAIN_ROOT="/path/to/your/obsidian/vault" .venv/bin/python index.py
   ```
   Re-run any time — incremental via mtime, only changed files get re-embedded.
4. Ask questions:
   ```
   .venv/bin/python ask.py "question about your notes"
   ```

### Optional: auto-reindex on a schedule (macOS)

`com.example.vault-brain.plist` is a launchd template. Copy it, fill in your real paths and `VAULT_BRAIN_ROOT`, then:
```
cp com.example.vault-brain.plist ~/Library/LaunchAgents/com.you.vault-brain.plist
# edit paths inside
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.you.vault-brain.plist
```
Runs on load and hourly (`StartInterval`). Retries 5x/30s on startup if Ollama isn't up yet.

## How it works

1. `index.py` — chunks vault markdown by heading, embeds with `nomic-embed-text`, stores in SQLite + sqlite-vec, incremental via mtime
2. `ask.py` — embeds the question, top-k retrieves, answers with the configured model, cites source notes
3. `chunker.py` — heading-based splitter; sections over 1500 chars split further by paragraph/bullet so facts don't get buried in oversized chunks

## Recommendations

- Generation model: pick based on your RAM — a 7-8B model fits comfortably in 16GB. Set via `VAULT_BRAIN_MODEL` env var.
- Embeddings: `nomic-embed-text` (pull first)
- Vector store: `sqlite-vec` — no server, single file, stdlib `sqlite3` compatible
- `Templates/`, `.obsidian/`, `.trash/` are skipped automatically
- Write your own eval set (question + expected source note) before tuning chunk size/k — tune only if retrieval misses on real questions
