import os
import sys
import time
from datetime import datetime

from sqlite_vec import serialize_float32

from chunker import chunk_markdown
from common import OllamaDown, embed, get_db

BATCH = 32


def _resolve_vault_root():
    root = os.environ.get("VAULT_BRAIN_ROOT")
    if not root:
        sys.exit("VAULT_BRAIN_ROOT is not set. Point it at your Obsidian vault root.")
    return os.path.expanduser(root)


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


def sync(db, vault_root=None):
    vault_root = vault_root or _resolve_vault_root()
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
        text = open(os.path.join(vault_root, path), encoding="utf-8", errors="replace").read()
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


# ponytail: retries cover Ollama still booting on RunAtLoad; not a general outage handler
RETRIES = 5
RETRY_DELAY = 30

if __name__ == "__main__":
    db = get_db()
    for attempt in range(RETRIES):
        try:
            indexed, skipped = sync(db)
            break
        except OllamaDown:
            if attempt + 1 == RETRIES:
                print(f"{datetime.now():%Y-%m-%d %H:%M} Ollama down after {RETRIES} attempts, skipping reindex", file=sys.stderr)
                sys.exit(0)
            time.sleep(RETRY_DELAY)
    print(f"{datetime.now():%Y-%m-%d %H:%M} indexed {indexed}, unchanged {skipped}", file=sys.stderr)
