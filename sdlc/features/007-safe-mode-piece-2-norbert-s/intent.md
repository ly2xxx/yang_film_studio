<!-- sdlc stage=intent model=deepseek-v4.1-flash:cloud from=idea,intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@a35876c -->
# Intent: Safe Mode piece 2 — Norbert's sets

**Owner:** @ly2xxx · **Status:** proposed (approving the review gate approves it)

## Problem
The person running Safe Mode can pick a story from the feeds, but has no repeatable way to turn that pick into Norbert's script. Doing it by hand means re-reading the feeds, counting time, checking every visible number and card field, and keeping the writing inside the show's safety and originality rules, which is slow and easy to get wrong. Without this piece, a picked topic cannot become a checked episode.

## Outcome
Safe Mode can take a picked story and produce a checked script: facts re-read from the feeds, timing at 2.6 words a second, every number a viewer sees accounted for, and a script that fits the approved segment, mood, card, length and borrowed-phrase rules, with each line's beat expressed as words rather than a number. The work lives in the `safemode` package under `shows/tech-daily/`, with a pilot episode that is an exact copy of the approved `docs/safe-mode/pilot/facts.json` and `script.json` and passes `check`, and tests that lock the number, beat-word and script checks. Existing Safe Mode behaviour is unchanged.

## Done when
- `python -m safemode write --pick topic.json --root shows/tech-daily/episodes` turns a picked story into a script whose fields are checked against the facts and writes `facts.json`, `script.json` and `check.json` (`problems`, `names`, `seconds`, `tries`) in `<root>/<episode>`; with no passing set it leaves no folder and ends with 1, every text a viewer sees — logline and buttons included — is checked for numbers, and 0–3 are free.
- `facts.py` returns `fetched`, `rule`, `story`, `sources` and `sections`, one section per picked item titled `<source>: <title> (<day>)`, re-read from the feeds by key; under 90 words in all it stops and names the missing items.
- `timing.py` computes tokens, beat, speech, line and clock values at 2.6 words a second; `numbers.py` recognizes comma/decimal figures, `k/m/bn/trillion`, currency, number words up to trillions, ordinals first to ninety-ninth, “half a million”, and both written and scaled forms of “4K” and “50m”, while flagging invented numbers.
- `write.py`'s `check` returns problems and names (capitalised words not found in the facts, never a problem); it checks the four card types (`title`, `stat`, `list`, `versus`) and their optional joke-answer button, rejects card text over the approved letter limits, reports wrong field types as problems instead of crashing, rejects scripts with a hook over 40 letters or an end card outside 1–3 lines, outside 120–185 seconds, with other than 6–9 segments of 1–4 lines in the four moods, or with a `BORROWED` phrase; a line's `beat` is words, never a number, must contain one of `BEATS`, and is absent when there is no beat; its prompt carries the approved Norbert, safety, facts and craft rules and makes up to 3 tries, sending problems back.
- `episodes/2026-12-22-pilot/` has `facts.json` and `script.json` that are exact copies of `docs/safe-mode/pilot/`, passes `check` with no problems, is the prompt's example, and no other pilot is written; `test_safe_mode_numbers.py` and `test_safe_mode_write.py` pass with no network, secrets or model files, and `ruff check shows` stays clean.
- The existing tests still pass.

## Not in scope
Voice generation, on-screen card rendering, video assembly or posting; other languages; real people's voices or faces; committing `.mp4` or `.wav` files; hand-writing or generating a new pilot script, since the pilot is the approved copy; and any change to `shows/sports-daily`, `bounce-back.yml` or `vdlc-book.yml`.

## Open questions
- Changed from the previous intent: the pilot is now an exact copy of the approved `docs/safe-mode/pilot/facts.json` and `script.json`, not a hand-written script; assumed those files are the source of truth and no other pilot is written.
- Changed from the previous intent: a line's `beat` is now words, never a number; assumed the allowed words are `BEATS` (laugh, applause, cheer, groan, gasp, rimshot, trombone, error chime, dial-up), and that a line without a beat has no `beat` key.
- The design does not define the `fetched` and `rule` fields in `facts.collect`; assumed `fetched` is the time the feeds were read and `rule` is the ad-safety rule statement the episode was checked against.

## Read with this
The idea names these files. Follow them where they are more exact than this intent.
- `docs/safe-mode/pilot/script.json`

## Design
Written from these approved sections, which the spec and plan stages read word for word:
- `docs/safe-mode.md#rules-for-every-piece`
- `docs/safe-mode.md#facts-the-plan-must-not-guess`
- `docs/safe-mode.md#done`
- `docs/safe-mode.md#piece-2`

