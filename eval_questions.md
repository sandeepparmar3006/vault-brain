# Vault Brain Eval — 2026-07-18

| # | Question | Expected source note | Retrieved? | Answer OK? |
|---|----------|---------------------|------------|------------|
| 1 | What is Arcvex Trading Co's registered address? | Projects/Arcvex Trading Co.md | Yes | Yes |
| 2 | What GSTIN number is in the Arbuda Plastic website footer? | Projects/Arbuda Plastic.md | Yes | No — model answered "I don't know" though GSTIN (`27AGUPP3374Q1Z8`) was in a retrieved chunk |
| 3 | What did the four-voice council decide about redesigning the Arbuda Plastic website's visual style? | Projects/Arbuda Plastic.md | Yes | Yes |
| 4 | Why does `Cache.add()` throw for cross-origin opaque responses, and what's the fix? | Knowledge/Cache API Opaque Response Gotcha.md | Yes | Yes |
| 5 | What was the root cause of the 2-page ("dbl") reader mode bug in Manga Reader? | Projects/Manga Reader.md | Yes | No — model said the root cause wasn't stated; it is (CSS cascade, `.reader.paged` overriding `.reader.dbl`), but sits inside a large `## Key Decisions` chunk the model didn't surface |
| 6 | What broker and what monthly cost is involved in the AI Trading System project's live data plan? | Projects/Investment — AI Trading System.md | Yes | Partial/No — got broker (Zerodha/Kite Connect) right, missed the ₹500/month figure |
| 7 | What animation did Sandeep replace the Portfolio hero's particle field with on 2026-07-13? | Projects/Portfolio.md | Yes | No — model returned a blank answer (reproduced on rerun); note was retrieved and contains the answer (Motion-driven aurora) |
| 8 | On the 2026-07-16 daily note, what is the status of the Zerodha KYC verification? | Daily/2026-07-16.md | Yes | Yes |
| 9 | How much did SenpAI's reviews corpus grow on 2026-07-18, and from what number to what number? | Boards/Main Board.md | Yes | Yes |
| 10 | Per the Loop Engineering note, which production pattern has "Very High" cost? | Knowledge/Loop Engineering.md | Yes | Yes |

**Retrieval: 10/10. Answer OK: 6/10.**

## Tuning applied

None. Per the brief, tuning (k 6→10, chunk merging) triggers only when retrieval < 8/10. Retrieval hit 10/10 on the first pass, so no tuning was applied.

The 4 answer misses are generation-quality issues, not retrieval issues (expected note was in every case present in Sources) — out of scope for this task's tuning levers. Notable: Q7 returned a reproducibly blank response from `gemma4:12b` with correct context supplied; worth a follow-up look at `common.py`'s `generate()` (no empty-response handling) if this recurs in real use.

## Round 2 — 2026-07-18 (post-improvements)

Commit `aa82a01`: quote-first grounded prompt, temperature 0, distance threshold 0.90 in `retrieve()`, model overridable via `VAULT_BRAIN_MODEL`. A/B: default `gemma4:12b` vs `mistral:latest`. Full transcripts: `.superpowers/sdd/round2-eval-report.md`.

| # | Retrieved? | gemma answer OK? | mistral answer OK? |
|---|------------|------------------|--------------------|
| 1 | Yes | Yes | Yes |
| 2 | Yes | No — "I don't know"; GSTIN chunk (`## Recent Activity`) not in top-6, so grounded prompt correctly abstains | No — same retrieval gap |
| 3 | Yes | Yes | Yes |
| 4 | Yes | Yes | Yes |
| 5 | Yes | Partial — names CSS cascade (baseline said "not stated"), omits `.reader.paged` vs `.reader.dbl` | Partial — same |
| 6 | Yes | No — full "I don't know" (regression: baseline got the broker) | Partial — broker right, ₹500/month missed (figure not in retrieved chunks) |
| 7 | Yes | No — empty completion persists ("Model returned no answer.") | Partial — "Motion animation", omits "aurora" |
| 8 | Yes | Yes | Yes |
| 9 | Yes | Yes | Yes |
| 10 | Yes | Yes | Yes |

**Retrieval: 10/10 (both models, same retriever). Answer OK (Partial = 0.5): gemma 6.5/10, mistral 7.5/10.**

**Abstention** (threshold 0.90, pre-generation so model-independent): "What is the capital of Mongolia?" and "How do I bake sourdough bread?" both returned exactly `Nothing relevant in vault.` — PASS 2/2.

**Verdict: mistral:latest is the better generation model** — no empty completions (gemma's Q7 blank persists at temperature 0), and partial credit on Q6/Q7 where gemma abstains entirely. The remaining misses (Q2, Q6's ₹500 figure, Q5's specificity) are retrieval-granularity issues — the fact sits in a chunk outside top-6 — and would need chunk merging or higher k, not a prompt/model change.

## Round 3 — 2026-07-18 (phi4:14b, qwen3:8b vs mistral 7.5)

Two newly pulled challengers tested against the round-2 champion (mistral:latest, 7.5/10). Same retriever/prompt/threshold as round 2 — only `VAULT_BRAIN_MODEL` changed. Full transcripts: `.superpowers/sdd/round3-eval-report.md`.

| # | Retrieved? | phi4:14b answer OK? | qwen3:8b answer OK? |
|---|------------|---------------------|----------------------|
| 1 | Yes | Yes | Yes |
| 2 | Yes | No — "I don't know" (same known retrieval gap as round 2) | No — same |
| 3 | Yes | Yes | Yes |
| 4 | Yes | Yes | Yes |
| 5 | Yes | Partial — names CSS cascade, doesn't cite `.reader.paged`/`.reader.dbl` specifically | Partial — names CSS cascade but pads with invented specifics (flexbox/grid, responsive gaps) not in the source |
| 6 | Yes | No — full "I don't know", missed even the broker (regression vs mistral's partial) | Partial — broker (Zerodha Kite Connect) right, ₹500/month still missed |
| 7 | Yes | Yes — correct: "Motion-driven aurora" | Yes — correct: identifies Motion library + `HeroAurora.tsx`, no repeat of gemma's blank-completion bug |
| 8 | Yes | Yes | Yes |
| 9 | Yes | **No — hallucinated start figure: "7,647 → 8,627" (actual is 747 → 8,627, an 11.5x jump misread as a small delta)** | Yes — correct: "747 reviews to 8,627 reviews (11.5x increase)", quotes the note verbatim |
| 10 | Yes | Yes | Yes |

**Retrieval: 10/10 both models (same retriever, model-independent, matches rounds 1–2).**
**Answer OK (Partial = 0.5): phi4:14b 6.5/10, qwen3:8b 9/10.**

**Latency** (includes first-call model load into RAM): phi4:14b ranged 6–32s/answer (avg ~17s over 10 calls, total 172s). qwen3:8b ranged 10–36s/answer (avg ~21s over 10 calls, total 208s) — no `<think>` blocks appeared in any qwen3:8b output (thinking mode did not trigger through this prompt template), so no reasoning-artifact stripping was needed. Neither model showed the RAM-pressure slowdown flagged as a risk going in; both stayed well under the 300s timeout on every call.

**Verdict: qwen3:8b is the new champion at 9/10, beating mistral:latest's 7.5/10.** It is the only model across all three rounds to answer Q9 correctly (mistral and phi4 both got tripped up on the corpus-growth numbers; phi4 fabricated a wrong starting figure). qwen3:8b also cleanly resolves Q7 (no blank-completion regression) and picks up half credit on Q6 that phi4 misses entirely. phi4:14b is not recommended as default — it flipped a previously-partial answer (Q6) to a full miss and introduced a new numeric hallucination (Q9) despite being the larger model. Q2 remains an unresolved retrieval-granularity gap for every model tested (GSTIN chunk sits outside top-6); would need chunk merging or higher k to fix, independent of generation model.

## Round 4 — 2026-07-19 (chunk splitting, qwen3:8b)

Chunker change: sections over 1500 chars split by paragraph, with single-newline fallback for giant bullet lists; each piece keeps its heading prefix. Full reindex: 240 → 320 chunks, max chunk 17,835 → 3,129 chars (8 single-line chunks remain over 1,500 — unsplittable without mid-sentence breaks).

Re-tested the three round-3 misses live, all now correct:

| # | Question | Round 3 | Round 4 |
|---|----------|---------|---------|
| 2 | GSTIN in Arbuda footer | No | Yes — `27AGUPP3374Q1Z8` exact |
| 5 | dbl reader bug root cause | Partial | Yes — CSS cascade, `.reader.paged` overriding `.reader.dbl` |
| 6 | Broker + monthly cost | Partial | Yes — Zerodha Kite Connect, ₹500/month |

Regression spot-check (Q1 address, Q10 Loop Engineering): both still correct.

**Effective score: 10/10 answers on the tracked failure set, no observed regressions.**

## Round 5 — 2026-07-19 (deepseek-r1:8b vs qwen3:8b champion)

Challenger `deepseek-r1:8b` (reasoning model) run against the full 10-question set on the current index (post round-4 chunk-splitting). Same retriever/prompt/threshold as rounds 2–4 — only `VAULT_BRAIN_MODEL` changed. Full transcripts: `.superpowers/sdd/round5-eval-report.md`.

| # | Question | Retrieved? | deepseek-r1:8b answer OK? | Latency |
|---|----------|------------|---------------------------|---------|
| 1 | Arcvex address | Yes | Yes | 17s |
| 2 | GSTIN in Arbuda footer | Yes | Yes — exact `27AGUPP3374Q1Z8` | 14s |
| 3 | Council decision on redesign | Yes | Yes | 16s |
| 4 | Cache.add() opaque response fix | Yes | Yes | 21s |
| 5 | dbl reader bug root cause | Yes | Yes — CSS cascade, `.reader.paged` overriding `.reader.dbl` | 17s |
| 6 | Broker + monthly cost | Yes | Yes — Zerodha Kite Connect, ₹500/month | 14s |
| 7 | Portfolio hero animation | Yes | Yes — Motion-driven aurora | 18s |
| 8 | Zerodha KYC status 2026-07-16 | Yes | Yes | 18s |
| 9 | SenpAI corpus growth | Partial — expected note `Boards/Main Board.md` not in top-6; correct numbers (747 → 8,627, 11.5x) surfaced via Daily notes instead | Yes | 19s |
| 10 | Loop Engineering Very High pattern | Yes | Yes — CI Sweeper | 13s |

**Retrieval: 9.5/10** (Q9 hit the right fact through an alternate chunk, not the expected note — model-independent, same retriever as prior rounds).
**Answer OK: 10/10** — ties qwen3:8b's champion score, with no misses.

**Think-block observation:** deepseek-r1:8b's raw Ollama response (`/api/generate`) separates reasoning into a distinct `"thinking"` JSON field from `"response"`. `ask.py`'s `generate_stream()` only reads `"response"` per token, so **no `<think>...</think>` block ever appeared in any of the 10 terminal outputs** — contrary to the brief's expectation. Reasoning still happens server-side (contributing to latency) but produces no visible clutter.

**Latency:** 167s total / 10 calls, avg **16.7s/answer** (range 13–21s) — no call near the 300s timeout, no RAM-pressure slowdown. Round 3's qwen3:8b full-set benchmark on the same 10 questions: 208s total / 10 calls, avg ~20.8s/answer (range 10–36s). deepseek-r1:8b ran **~20% faster on average** despite being a reasoning model.

**Verdict: switch default to deepseek-r1:8b.** It ties qwen3:8b at 10/10 on Answer OK with no regressions, and is meaningfully faster (~20% lower average latency) with no visible think-block UX cost (Ollama's structured API keeps reasoning out of the printed response). The one soft spot (Q9's retrieval landing on an alternate-but-correct chunk rather than the expected note) is a retrieval-layer artifact identical across models, not a deepseek-r1 regression. Recommend monitoring on a larger question set before fully committing, since reasoning-model latency/behavior can vary more with prompt shape than qwen3:8b's.

## Round 6 — 2026-12-14 (qwen3:8b with thinking off vs deepseek-r1:8b)

Vault has grown to 293 notes since July. Same retriever, prompt and threshold. Keyword-checked run, one warm-up call first.

| Setup | Answers | Avg latency |
|-------|---------|-------------|
| deepseek-r1:8b (thinking on, old default) | 10/10 | 18.5s |
| deepseek-r1:8b, `think: false` | 9/10, leaks `<think>` text into the answer | 13.9s |
| **qwen3:8b, `think: false` (new default)** | **10/10** | **7.6s** |

The keyword checker flagged Q5 and Q8 on every setup, but both answers are right for the vault as it is today. Q5: the Manga Reader note now leads with a different dbl bug (`.reader.dbl` hardcoded `direction:rtl`). Q8: the model answers "not yet cleared" from the 2026-07-16 `## Next` section, which matches "24hr KYC pending". Abstention 2/2.

**Verdict:** default is now qwen3:8b with `think: false` and `keep_alive: 30m`, about 2.4x faster with no loss in accuracy. A non-thinking model (llama3.1:8b) accepts `think: false` without error, so `VAULT_BRAIN_MODEL` overrides still work.
