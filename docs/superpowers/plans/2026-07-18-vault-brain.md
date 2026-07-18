# Vault Brain Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Offline CLI assistant over the Obsidian vault — local embeddings + local model via Ollama, answers with source citations.

**Architecture:** Three small Python files. `common.py` holds Ollama HTTP calls and DB setup. `index.py` chunks vault markdown by heading, embeds via `nomic-embed-text`, stores in SQLite + sqlite-vec, incremental via file mtime. `ask.py` embeds a question, retrieves top-k chunks, prompts `gemma4:12b`, prints answer + sources.

**Tech Stack:** Python 3.11+ (system python3), `sqlite-vec` (only pip dep), Ollama HTTP API via stdlib `urllib` (no client lib).

## Global Constraints

- Vault root: `/Users/sandeepparmar/Obsidian Vault/Sandeep`
- Skip `Templates/` directory when indexing (vault rule: do not touch)
- Generation model: `gemma4:12b` (already pulled). Never use `qwen3.6` (23 GB, swaps on 16 GB RAM)
- Embedding model: `nomic-embed-text` (768 dimensions)
- DB file: `vault.db` in project root (gitignored)
- Ollama endpoint: `http://localhost:11434`
- No em dashes rule does NOT apply (internal tool, not deliverable content)
- Empty retrieval must answer "Nothing relevant in vault." — never hallucinate

---

### Task 1: Project scaffolding + Ollama/DB helpers

**Files:**
- Create: `common.py`
- Create: `.gitignore`
- Create: `requirements.txt`

**Interfaces:**
- Produces: `embed(texts: list[str]) -> list[list[float]]`, `generate(prompt: str) -> str`, `get_db(path: str = "vault.db") -> sqlite3.Connection` (schema created, sqlite-vec loaded). `OllamaDown(RuntimeError)` raised when Ollama unreachable.

- [ ] **Step 1: Write requirements.txt and .gitignore**

`requirements.txt`:
```
sqlite-vec
```

`.gitignore`:
```
vault.db
__pycache__/
.venv/
```

- [ ] **Step 2: Create venv and install**

Run: `cd ~/.claude/projects/vault-brain && python3 -m venv .venv && .venv/bin/pip install -q sqlite-vec pytest`
Expected: exits 0. All later commands use `.venv/bin/python` / `.venv/bin/pytest`.

- [ ] **Step 3: Write common.py**

```python
import json
import sqlite3
import urllib.error
import urllib.request

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
GEN_MODEL = "gemma4:12b"
DIM = 768


class OllamaDown(RuntimeError):
    pass


def _post(path, payload):
    req = urllib.request.Request(
        OLLAMA + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)
    except urllib.error.URLError as e:
        raise OllamaDown(f"Ollama not reachable at {OLLAMA} — is it running? ({e})") from e


def embed(texts):
    return _post("/api/embed", {"model": EMBED_MODEL, "input": texts})["embeddings"]


def generate(prompt):
    return _post("/api/generate", {"model": GEN_MODEL, "prompt": prompt, "stream": False})["response"]


def get_db(path="vault.db"):
    import sqlite_vec

    db = sqlite3.connect(path)
    db.enable_load_extension(True)
    sqlite_vec.load(db)
    db.enable_load_extension(False)
    db.executescript(
        f"""
        CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, mtime REAL);
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY, path TEXT, heading TEXT, text TEXT
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS vec_chunks USING vec0(embedding float[{DIM}]);
        """
    )
    return db
```

- [ ] **Step 4: Smoke-check DB helper**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/python -c "import common; db = common.get_db(':memory:'); print(db.execute('select count(*) from chunks').fetchone())"`
Expected: `(0,)`

- [ ] **Step 5: Commit**

```bash
git add common.py requirements.txt .gitignore
git commit -m "feat: scaffolding — Ollama helpers and sqlite-vec schema"
```

---

### Task 2: Markdown chunker

**Files:**
- Create: `chunker.py`
- Test: `test_chunker.py`

**Interfaces:**
- Produces: `chunk_markdown(text: str, path: str) -> list[dict]` where each dict is `{"path": str, "heading": str, "text": str}`. Splits on `#`–`######` heading lines; content before the first heading gets heading `""`. Frontmatter (leading `---` block) is kept inside the first chunk's text. Chunks whose text is blank are dropped.

- [ ] **Step 1: Write the failing test**

`test_chunker.py`:
```python
from chunker import chunk_markdown

DOC = """---
type: project
---
intro line

# Alpha
alpha body

## Beta
beta body

# Empty
"""


def test_splits_on_headings():
    chunks = chunk_markdown(DOC, "Projects/x.md")
    headings = [c["heading"] for c in chunks]
    assert headings == ["", "# Alpha", "## Beta"]
    assert chunks[0]["text"].startswith("---")
    assert "alpha body" in chunks[1]["text"]
    assert all(c["path"] == "Projects/x.md" for c in chunks)


def test_drops_blank_chunks():
    chunks = chunk_markdown("# Only\n\n", "a.md")
    assert chunks == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest test_chunker.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'chunker'`

- [ ] **Step 3: Write chunker.py**

```python
import re

HEADING = re.compile(r"^(#{1,6} .*)$", re.M)


def chunk_markdown(text, path):
    parts = HEADING.split(text)
    chunks = []
    if parts[0].strip():
        chunks.append({"path": path, "heading": "", "text": parts[0].strip()})
    for i in range(1, len(parts), 2):
        heading, body = parts[i].strip(), parts[i + 1].strip()
        if body:
            chunks.append({"path": path, "heading": heading, "text": f"{heading}\n{body}"})
    return chunks
```

Note: heading-only sections (no body) are dropped — the heading text alone carries no answerable content.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest test_chunker.py -q`
Expected: `2 passed`

- [ ] **Step 5: Commit**

```bash
git add chunker.py test_chunker.py
git commit -m "feat: heading-based markdown chunker"
```

---

### Task 3: Indexer with incremental mtime refresh

**Files:**
- Create: `index.py`
- Test: `test_index.py`

**Interfaces:**
- Consumes: `chunk_markdown` from Task 2; `embed`, `get_db`, `DIM` from Task 1.
- Produces: `sync(db, vault_root: str) -> tuple[int, int]` returning `(files_indexed, files_skipped)`. Re-embeds a file only when its mtime differs from the stored one; deletes stale rows for changed/removed files first. `vec_chunks.rowid` equals `chunks.id`. CLI entry: `python index.py` indexes the real vault.

- [ ] **Step 1: Write the failing test (fake embedder, tmp vault)**

`test_index.py`:
```python
import common
import index


def fake_embed(texts):
    return [[0.0] * common.DIM for _ in texts]


def make_vault(tmp_path):
    (tmp_path / "Templates").mkdir()
    (tmp_path / "Templates" / "t.md").write_text("# Template\nskip me")
    (tmp_path / "note.md").write_text("# A\nhello vault")
    return tmp_path


def test_sync_indexes_and_skips_templates(tmp_path, monkeypatch):
    monkeypatch.setattr(index, "embed", fake_embed)
    db = common.get_db(":memory:")
    vault = make_vault(tmp_path)
    indexed, skipped = index.sync(db, str(vault))
    assert indexed == 1
    paths = [r[0] for r in db.execute("select path from chunks")]
    assert paths == ["note.md"]


def test_sync_is_incremental(tmp_path, monkeypatch):
    monkeypatch.setattr(index, "embed", fake_embed)
    db = common.get_db(":memory:")
    vault = make_vault(tmp_path)
    index.sync(db, str(vault))
    indexed, skipped = index.sync(db, str(vault))
    assert indexed == 0 and skipped == 1


def test_removed_file_rows_deleted(tmp_path, monkeypatch):
    monkeypatch.setattr(index, "embed", fake_embed)
    db = common.get_db(":memory:")
    vault = make_vault(tmp_path)
    index.sync(db, str(vault))
    (vault / "note.md").unlink()
    index.sync(db, str(vault))
    assert db.execute("select count(*) from chunks").fetchone()[0] == 0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest test_index.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'index'`

- [ ] **Step 3: Write index.py**

```python
import os
import sys

from sqlite_vec import serialize_float32

from chunker import chunk_markdown
from common import embed, get_db

VAULT = "/Users/sandeepparmar/Obsidian Vault/Sandeep"
BATCH = 32


def _vault_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("Templates", ".obsidian", ".trash")]
        for f in filenames:
            if f.endswith(".md"):
                full = os.path.join(dirpath, f)
                yield os.path.relpath(full, root), os.path.getmtime(full)


def _delete_file_rows(db, path):
    ids = [r[0] for r in db.execute("select id from chunks where path=?", (path,))]
    db.executemany("delete from vec_chunks where rowid=?", [(i,) for i in ids])
    db.execute("delete from chunks where path=?", (path,))
    db.execute("delete from files where path=?", (path,))


def sync(db, vault_root=VAULT):
    on_disk = dict(_vault_files(vault_root))
    stored = dict(db.execute("select path, mtime from files"))

    for gone in set(stored) - set(on_disk):
        _delete_file_rows(db, gone)

    indexed = skipped = 0
    for path, mtime in on_disk.items():
        if stored.get(path) == mtime:
            skipped += 1
            continue
        _delete_file_rows(db, path)
        text = open(os.path.join(vault_root, path), encoding="utf-8").read()
        chunks = chunk_markdown(text, path)
        for i in range(0, len(chunks), BATCH):
            batch = chunks[i : i + BATCH]
            vecs = embed([c["text"] for c in batch])
            for c, v in zip(batch, vecs):
                cur = db.execute(
                    "insert into chunks (path, heading, text) values (?,?,?)",
                    (c["path"], c["heading"], c["text"]),
                )
                db.execute(
                    "insert into vec_chunks (rowid, embedding) values (?,?)",
                    (cur.lastrowid, serialize_float32(v)),
                )
        db.execute("insert or replace into files (path, mtime) values (?,?)", (path, mtime))
        db.commit()
        indexed += 1
    db.commit()
    return indexed, skipped


if __name__ == "__main__":
    db = get_db()
    indexed, skipped = sync(db)
    print(f"indexed {indexed}, unchanged {skipped}", file=sys.stderr)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest -q`
Expected: `5 passed` (2 chunker + 3 index)

- [ ] **Step 5: Pull embedding model and index the real vault**

Run: `ollama pull nomic-embed-text && cd ~/.claude/projects/vault-brain && .venv/bin/python index.py`
Expected: `indexed N, unchanged 0` with N > 0. Re-run: `indexed 0, unchanged N`.

- [ ] **Step 6: Commit**

```bash
git add index.py test_index.py
git commit -m "feat: incremental vault indexer with sqlite-vec storage"
```

---

### Task 4: Query CLI

**Files:**
- Create: `ask.py`
- Test: `test_ask.py`

**Interfaces:**
- Consumes: `embed`, `generate`, `get_db` from Task 1; DB rows written by Task 3.
- Produces: `retrieve(db, question: str, k: int = 6) -> list[dict]` (`{"path", "heading", "text"}`), `answer(db, question: str) -> str`. CLI: `python ask.py "question"` prints answer, then `Sources:` list. Empty retrieval prints exactly `Nothing relevant in vault.`

- [ ] **Step 1: Write the failing test**

`test_ask.py`:
```python
import common
import ask


def _seeded_db(monkeypatch, vec):
    from sqlite_vec import serialize_float32

    db = common.get_db(":memory:")
    cur = db.execute(
        "insert into chunks (path, heading, text) values (?,?,?)",
        ("Businesses/Arcvex Trading Co.md", "# Status", "Arcvex is establishing"),
    )
    db.execute(
        "insert into vec_chunks (rowid, embedding) values (?,?)",
        (cur.lastrowid, serialize_float32(vec)),
    )
    monkeypatch.setattr(ask, "embed", lambda texts: [vec])
    return db


def test_retrieve_returns_seeded_chunk(monkeypatch):
    vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, vec)
    hits = ask.retrieve(db, "arcvex status")
    assert hits[0]["path"] == "Businesses/Arcvex Trading Co.md"
    assert hits[0]["text"] == "Arcvex is establishing"


def test_empty_db_answers_nothing_relevant(monkeypatch):
    db = common.get_db(":memory:")
    monkeypatch.setattr(ask, "embed", lambda texts: [[0.0] * common.DIM])
    assert ask.answer(db, "anything") == "Nothing relevant in vault."


def test_answer_cites_sources(monkeypatch):
    vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, vec)
    monkeypatch.setattr(ask, "generate", lambda prompt: "Establishing.")
    out = ask.answer(db, "arcvex status")
    assert "Establishing." in out
    assert "Businesses/Arcvex Trading Co.md" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest test_ask.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'ask'`

- [ ] **Step 3: Write ask.py**

```python
import sys

from sqlite_vec import serialize_float32

from common import embed, generate, get_db

PROMPT = """You are answering from the user's personal notes. Use ONLY the context below.
If the context does not answer the question, say you don't know.

Context:
{context}

Question: {question}

Answer:"""


def retrieve(db, question, k=6):
    qvec = serialize_float32(embed([question])[0])
    rows = db.execute(
        """select c.path, c.heading, c.text
           from vec_chunks v join chunks c on c.id = v.rowid
           where v.embedding match ? and v.k = ?
           order by v.distance""",
        (qvec, k),
    ).fetchall()
    return [{"path": p, "heading": h, "text": t} for p, h, t in rows]


def answer(db, question):
    hits = retrieve(db, question)
    if not hits:
        return "Nothing relevant in vault."
    context = "\n\n---\n\n".join(f"[{h['path']} {h['heading']}]\n{h['text']}" for h in hits)
    reply = generate(PROMPT.format(context=context, question=question)).strip()
    sources = "\n".join(f"  - {h['path']} {h['heading']}".rstrip() for h in hits)
    return f"{reply}\n\nSources:\n{sources}"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: ask.py "question"')
    print(answer(get_db(), " ".join(sys.argv[1:])))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/pytest -q`
Expected: `8 passed`

- [ ] **Step 5: End-to-end check against real vault**

Run: `cd ~/.claude/projects/vault-brain && .venv/bin/python ask.py "What is Arcvex Trading Co and what is its current status?"`
Expected: coherent answer mentioning establishing/trading, `Sources:` listing `Businesses/Arcvex Trading Co.md` or similar. This requires Ollama running and Task 3's real index.

- [ ] **Step 6: Commit**

```bash
git add ask.py test_ask.py
git commit -m "feat: query CLI with top-k retrieval and cited sources"
```

---

### Task 5: Quality pass — 10-question eval

**Files:**
- Create: `eval_questions.md`

**Interfaces:**
- Consumes: `ask.py` CLI from Task 4.
- Produces: documented eval results + any tuning applied (k, BATCH). No code interface.

- [ ] **Step 1: Write eval_questions.md with 10 real questions**

Pick 10 questions whose answers verifiably exist in the vault (check the notes first). Template:

```markdown
# Vault Brain Eval — 2026-07-18

| # | Question | Expected source note | Retrieved? | Answer OK? |
|---|----------|---------------------|------------|------------|
| 1 | What is Arcvex Trading Co's registered address? | Businesses/Arcvex Trading Co.md | | |
...
```

Cover a spread: business facts, project decisions, people, daily-note events, finance-adjacent (read-only questions fine).

- [ ] **Step 2: Run all 10 through ask.py, record results**

Run each: `.venv/bin/python ask.py "<question>"`
Record in the table: expected note in `Sources:`? Answer factually right vs the note?

- [ ] **Step 3: Tune if below 8/10 retrieval hits**

Levers, in order: raise `k` in `ask.py` `retrieve` (6 → 10); if chunks too tiny to match, merge sub-heading chunks under their parent in `chunker.py`. Re-run failing questions after each change. Record final score.

- [ ] **Step 4: Update README status**

Change README status line to: `Status: working. Index: python index.py. Ask: python ask.py "question". Eval: <score>/10.`

- [ ] **Step 5: Commit**

```bash
git add eval_questions.md README.md ask.py chunker.py
git commit -m "test: 10-question retrieval eval and tuning"
```
