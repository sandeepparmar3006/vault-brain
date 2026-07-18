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


def test_splits_giant_bullet_lists():
    bullets = "\n".join(f"- bullet {i} " + "x" * 300 for i in range(20))
    chunks = chunk_markdown(f"## Decisions\n{bullets}", "c.md")
    assert len(chunks) > 1
    assert all(len(c["text"]) <= 1500 + len("## Decisions\n") for c in chunks)
    joined = "".join(c["text"] for c in chunks)
    assert all(f"- bullet {i}" in joined for i in range(20))


def test_splits_oversized_sections():
    paras = "\n\n".join(f"paragraph {i} " + "x" * 400 for i in range(10))
    chunks = chunk_markdown(f"# Big\n{paras}", "b.md")
    assert len(chunks) > 1
    assert all(len(c["text"]) <= 1500 + len("# Big\n") for c in chunks)
    assert all(c["text"].startswith("# Big\n") for c in chunks)
    assert all(c["heading"] == "# Big" for c in chunks)
    joined = "".join(c["text"] for c in chunks)
    assert all(f"paragraph {i}" in joined for i in range(10))
