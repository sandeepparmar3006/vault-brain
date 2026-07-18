import sys

from sqlite_vec import serialize_float32

from common import embed, generate, generate_stream, get_db

PROMPT = """You answer questions from the user's personal notes. The context below contains excerpts from those notes.

Rules:
- Answer using ONLY the context. No outside knowledge.
- First quote the exact sentence(s) from the context that answer the question, then give a short answer based on them.
- Copy numbers, IDs, dates, and names exactly as written in the context.
- If the context does not contain the answer, reply exactly: I don't know.

Context:
{context}

Question: {question}

Quote:"""

# ponytail: threshold from 2026-07-18 calibration — relevant best-hit <= 0.779,
# irrelevant best >= 0.904 on 10+4 question sample. Recalibrate if embed model changes.
MAX_DIST = 0.90


def retrieve(db, question, k=6):
    qvec = serialize_float32(embed([question])[0])
    rows = db.execute(
        """select c.path, c.heading, c.text, v.distance
           from vec_chunks v join chunks c on c.id = v.rowid
           where v.embedding match ? and v.k = ?
           order by v.distance""",
        (qvec, k),
    ).fetchall()
    return [{"path": p, "heading": h, "text": t} for p, h, t, d in rows if d < MAX_DIST]


def _context(hits):
    return "\n\n---\n\n".join(f"[{h['path']} {h['heading']}]\n{h['text']}" for h in hits)


def _sources(hits):
    return "\n".join(f"  - {h['path']} {h['heading']}".rstrip() for h in hits)


def answer(db, question):
    hits = retrieve(db, question)
    if not hits:
        return "Nothing relevant in vault."
    reply = generate(PROMPT.format(context=_context(hits), question=question)).strip()
    return f"{reply}\n\nSources:\n{_sources(hits)}"


def answer_streaming(db, question, out=None):
    out = out or sys.stdout
    hits = retrieve(db, question)
    if not hits:
        print("Nothing relevant in vault.", file=out)
        return
    prompt = PROMPT.format(context=_context(hits), question=question)
    emitted = False
    for tok in generate_stream(prompt):
        print(tok, end="", file=out, flush=True)
        emitted = True
    if not emitted:
        print("Model returned no answer.", end="", file=out)
    print(f"\n\nSources:\n{_sources(hits)}", file=out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: ask.py "question"')
    answer_streaming(get_db(), " ".join(sys.argv[1:]))
