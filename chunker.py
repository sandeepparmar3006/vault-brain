import re

HEADING = re.compile(r"^(#{1,6} .*)$", re.M)
# ponytail: single lines longer than MAX_CHUNK stay whole (8 in vault, max 3.1k) —
# splitting mid-sentence would hurt more than a slightly oversized chunk
MAX_CHUNK = 1500


def _split_body(body):
    units = []
    for para in body.split("\n\n"):
        if len(para) > MAX_CHUNK:
            units.extend(para.split("\n"))
        else:
            units.append(para)
    pieces, cur = [], ""
    for unit in units:
        if cur and len(cur) + len(unit) + 1 > MAX_CHUNK:
            pieces.append(cur)
            cur = unit
        else:
            cur = f"{cur}\n{unit}" if cur else unit
    if cur.strip():
        pieces.append(cur)
    return pieces


def _emit(chunks, path, heading, body):
    prefix = f"{heading}\n" if heading else ""
    for piece in _split_body(body) if len(body) > MAX_CHUNK else [body]:
        chunks.append({"path": path, "heading": heading, "text": f"{prefix}{piece}"})


def chunk_markdown(text, path):
    parts = HEADING.split(text)
    chunks = []
    if parts[0].strip():
        _emit(chunks, path, "", parts[0].strip())
    for i in range(1, len(parts), 2):
        heading, body = parts[i].strip(), parts[i + 1].strip()
        if body:
            _emit(chunks, path, heading, body)
    return chunks
