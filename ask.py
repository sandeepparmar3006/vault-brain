import sys

from sqlite_vec import serialize_float32

from common import embed, generate, get_db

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
