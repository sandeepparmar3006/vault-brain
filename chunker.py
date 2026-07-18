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
