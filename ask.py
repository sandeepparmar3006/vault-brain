import sys

from sqlite_vec import serialize_float32

from common import embed, generate, get_db

PROMPT = """You are answering from the user's personal notes. Use ONLY the context below.
If the context does not answer the question, say you don't know.

Context:
{context}

Question: {question}

Answer:"""


def retrieve(db, question, k=6):
    qvec = serialize_float32(embed([question])[0])
    rows = db.execute(
        """select c.path, c.heading, c.text
           from vec_chunks v join chunks c on c.id = v.rowid
           where v.embedding match ? and v.k = ?
           order by v.distance""",
        (qvec, k),
    ).fetchall()
    return [{"path": p, "heading": h, "text": t} for p, h, t in rows]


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
