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
