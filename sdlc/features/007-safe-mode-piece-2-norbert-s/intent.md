<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@d5c558f -->
# Intent: Safe Mode piece 2 — Norbert's sets

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The person running Safe Mode can pick a story from the feeds, but has no repeatable way to turn that pick into Norbert's script. Doing it by hand means re-reading the feeds, counting time, checking every visible number and card field, and keeping the writing inside the show's safety and originality rules, which is slow and easy to get wrong. Without this piece, a picked topic cannot become a checked episode.

## Outcome
Safe Mode can take a picked story and produce a checked script: facts re-read from the feeds, timing at 2.6 words a second, every number a viewer sees accounted for, and a script that fits the approved segment, mood, card, length and borrowed-phrase rules. The work lives in the `safemode` package under `shows/tech-daily/`, with a pilot episode that demonstrates a passing script and tests that lock the number and script checks. Existing Safe Mode behaviour is unchanged.

## Done when
- `python -m safemode write` turns a picked story into a script whose fields are checked against the facts, with every text a viewer sees — logline and buttons included — checked for numbers, and 0–3 free.
- `facts.py` returns `fetched`, `rule`, `story`, `sources` and `sections`, one section per picked item, re-read from the feeds by key; under 90 words it stops and names the missing items.
- `timing.py` computes tokens, beat, speech, line and clock values at 2.6 words a second; `numbers.py` recognizes comma/decimal figures, `k/m/bn/trillion`, currency, number words up to trillions, ordinals first to ninety-ninth, “half a million”, and both written and scaled forms of “4K” and “50m”, while flagging invented numbers.
- `write.py` checks the four card types (`title`, `stat`, `list`, `versus`) and their optional joke-answer button, rejects card text over the approved letter limits, reports wrong field types as problems instead of crashing, rejects scripts outside 120–185 seconds, with other than 6–9 segments of 1–4 lines in the four moods, or with a `BORROWED` phrase; its prompt carries the approved Norbert, safety, facts and craft rules and makes up to 3 tries, sending problems back.
- `episodes/2026-12-22-pilot/` has `facts.json` and a hand-written `script.json` that passes `check` and serves as the prompt's example; `test_safe_mode_numbers.py` and `test_safe_mode_write.py` pass with no network, secrets or model files, and `ruff check shows` stays clean.
- The existing tests still pass.

## Not in scope
Voice generation, on-screen card rendering, video assembly or posting; other languages; real people's voices or faces; committing `.mp4` or `.wav` files; and any change to `shows/sports-daily`, `bounce-back.yml` or `vdlc-book.yml`.

## Open questions
- The design does not define the `fetched` and `rule` fields in `facts.collect`; assumed `fetched` is the time the feeds were read and `rule` is the ad-safety rule statement the episode was checked against.
- The `write` command's arguments and output paths are not named; assumed it reads the pick file produced by `pick` and writes the episode's `facts.json` and checked `script.json` in that episode folder.
- The 90-word stop in `facts.collect` does not say whether it applies to each item or the whole story; assumed it applies to the collected story text, matching the 90-word threshold used when stories are suggested.

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#done`
- `docs/safe-mode.md#piece-2`

