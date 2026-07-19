import json
import os
import sqlite3
import urllib.error
import urllib.request

OLLAMA = "http://localhost:11434"
EMBED_MODEL = "nomic-embed-text"
GEN_MODEL = os.environ.get("VAULT_BRAIN_MODEL", "deepseek-r1:8b")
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


def generate_stream(prompt):
    req = urllib.request.Request(
        OLLAMA + "/api/generate",
        data=json.dumps(
            {"model": GEN_MODEL, "prompt": prompt, "stream": True, "options": {"temperature": 0}}
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for line in r:
                tok = json.loads(line).get("response")
                if tok:
                    yield tok
    except urllib.error.URLError as e:
        raise OllamaDown(f"Ollama not reachable at {OLLAMA} — is it running? ({e})") from e


def generate(prompt):
    reply = _post(
        "/api/generate",
        {"model": GEN_MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
    )["response"]
    if not reply.strip():
        return "Model returned no answer."
    return reply


DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vault.db")


def get_db(path=DB_PATH):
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
