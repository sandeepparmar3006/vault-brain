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


def test_far_chunks_filtered_out(monkeypatch):
    chunk_vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, chunk_vec)
    query_vec = [0.0, 1.0] + [0.0] * (common.DIM - 2)
    monkeypatch.setattr(ask, "embed", lambda texts: [query_vec])
    assert ask.retrieve(db, "unrelated question") == []
    assert ask.answer(db, "unrelated question") == "Nothing relevant in vault."


def test_answer_streaming_emits_tokens_and_sources(monkeypatch, capsys):
    vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, vec)
    monkeypatch.setattr(ask, "generate_stream", lambda prompt: iter(["Estab", "lishing."]))
    ask.answer_streaming(db, "arcvex status")
    out = capsys.readouterr().out
    assert out.startswith("Establishing.")
    assert "Sources:\n  - Businesses/Arcvex Trading Co.md # Status" in out


def test_answer_streaming_empty_stream(monkeypatch, capsys):
    vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, vec)
    monkeypatch.setattr(ask, "generate_stream", lambda prompt: iter([]))
    ask.answer_streaming(db, "arcvex status")
    assert "Model returned no answer." in capsys.readouterr().out


def test_answer_cites_sources(monkeypatch):
    vec = [1.0] + [0.0] * (common.DIM - 1)
    db = _seeded_db(monkeypatch, vec)
    monkeypatch.setattr(ask, "generate", lambda prompt: "Establishing.")
    out = ask.answer(db, "arcvex status")
    assert "Establishing." in out
    assert "Businesses/Arcvex Trading Co.md" in out
