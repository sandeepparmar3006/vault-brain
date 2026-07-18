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
