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
