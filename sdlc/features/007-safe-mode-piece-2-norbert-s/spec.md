<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@9c7d51a -->
## Summary
Add the `safemode` write path that turns a picked story into a checked Norbert script: re-read facts from the feeds, compute timing at 2.6 words a second, validate every viewer-visible number, enforce the approved card, segment, mood, length and borrowed-phrase rules, and retry the model with problems. Add the pilot episode and tests that prove the number and script checks without network, secrets or model files. Existing Safe Mode `find` and `pick` behaviour is unchanged.

## Behaviour
1. Given a pick file from `pick` with an `episode` and `topic.sources`, and re-read feed items containing every source key, when `python -m safemode write` runs with a fake model returning a passing script, then it writes `facts.json` and a checked `script.json` under that episode folder and exits 0.
2. Given the first model answer has a `check` problem and the second answer passes, when `write` runs, then it calls the model a second time with the first problem in the prompt and writes the second script.
3. Given three model answers all have `check` problems, when `write` runs, then it makes exactly three model calls, reports the problems, and writes no checked `script.json`.
4. Given a topic and re-read feed items, when `facts.collect` returns, then the result has exactly `fetched`, `rule`, `story`, `sources` and `sections`; each `sources` entry has only `title` and `url`; each `sections` entry has only `title` and `lines`.
5. Given `topic.sources` contains N keys, when `facts.collect` succeeds, then `sections` has N entries in `topic.sources` order.
6. Given re-read feed items whose titles differ from the pick’s stored titles but whose keys match `topic.sources[].key`, when `facts.collect` runs, then each section and source uses the re-read item’s title, text and URL rather than the stored title.
7. Given a `topic.sources[].key` has no matching re-read feed item, when `facts.collect` runs, then it stops without returning a facts dict and reports that missing key.
8. Given the collected `story` text is under 90 words, when `facts.collect` runs, then it stops without returning a facts dict and reports the picked items that could not supply enough text.
9. Given text with 26 whitespace-separated words, when `timing.tokens` is called, then it reports 26 tokens.
10. Given 26 tokens, when `timing.speech_seconds` is computed, then it reports 10.0 seconds at 2.6 words a second.
11. Given a line with 26 tokens and a beat of 2 seconds, when `timing.line_seconds` is computed, then it reports 12.0 seconds.
12. Given a script with known line text and beats, when `timing.timeline` and `timing.apply_timing` are used, then every line carries token, beat, speech, line and clock values computed at 2.6 words a second.
13. Given text containing `1,234.5` or a currency amount, when `numbers` is called, then the figure is returned as a numeric value.
14. Given text containing a figure with `k`, `m`, `bn` or `trillion`, when `numbers` is called, then the scaled numeric value is returned.
15. Given text containing number words up to trillions, when `numbers` is called, then the numeric value is returned.
16. Given text containing an ordinal from first through ninety-ninth, when `numbers` is called, then the ordinal’s numeric value is returned.
17. Given the text `half a million`, when `numbers` is called, then `500000` is returned.
18. Given the text `4K`, when `numbers` is called, then both `4` and `4000` are returned; given `50m`, then both `50` and `50000000` are returned.
19. Given `known` contains `42`, when `invented("42 and 43", known)` is called, then only `43` is returned, and numbers `0` through `3` are never returned.
20. Given a script with a viewer-visible number not present in `facts`, including in `logline`, a card `button`, or any other viewer-visible text field, when `check` runs, then a problem is returned naming the invented number.
21. Given a script field has the wrong type, when `check` runs, then a problem is returned and `check` does not raise.
22. Given a script whose total timing is outside 120–185 seconds, when `check` runs, then a duration problem is returned.
23. Given a script with fewer than 6 or more than 9 segments, when `check` runs, then a segment-count problem is returned.
24. Given a segment with fewer than 1 or more than 4 lines, when `check` runs, then a line-count problem is returned.
25. Given a line whose `mood` is not `happy`, `excited`, `shock` or `deadpan`, when `check` runs, then a mood problem is returned.
26. Given a hook longer than 40 letters or not in sentence case, when `check` runs, then a hook problem is returned.
27. Given an `end_card` that is not 1–3 lines, when `check` runs, then an end-card problem is returned.
28. Given a `title` card whose `title` exceeds 28 letters or whose `subtitle` exceeds 80 letters, when `check` runs, then a card problem is returned.
29. Given a `stat` card whose `title` exceeds 28 letters, `big` exceeds 7 letters, or `label` exceeds 60 letters, when `check` runs, then a card problem is returned.
30. Given a `list` card whose `title` exceeds 28 letters, whose `items` count is not 2–4, or whose item exceeds 30 letters, when `check` runs, then a card problem is returned.
31. Given a `versus` card whose `title` exceeds 28 letters, or whose left or right `name` exceeds 14 letters or `value` exceeds 7 letters, when `check` runs, then a card problem is returned.
32. Given any card’s optional `button` exceeds 14 letters, when `check` runs, then a button problem is returned.
33. Given a card whose type is not `title`, `stat`, `list` or `versus`, when `check` runs, then a card-type problem is returned.
34. Given any script text contains `bazinga`, `have you tried turning it off and on`, `that's my spot`, `Moss`, `Sheldon`, or either series’ name, when `check` runs, then a borrowed-phrase problem is returned.
35. Given `episodes/2026-12-22-pilot/facts.json` and its hand-written `script.json`, when `check` runs, then no problems are returned.
36. Given a prompt is built for a topic, when inspected, then it contains the approved Norbert, safety, facts and craft rules and uses the pilot `script.json` as its example.
37. Given `test_safe_mode_numbers.py` and `test_safe_mode_write.py` run without network, secrets or model files, then they pass.
38. Given `ruff check shows`, when run, then it stays clean.
39. Given the existing Safe Mode tests, when run with the CLI help expectation updated for the new `write` command, then the existing `find` and `pick` behaviour still passes.

## Interfaces

### `shows/tech-daily/safemode/facts.py`
```python
def collect(topic: dict, items: list[dict]) -> dict
```
Returns:
```python
{
    "fetched": str,
    "rule": str,
    "story": str,
    "sources": [{"title": str, "url": str}],
    "sections": [{"title": str, "lines": list[str]}],
}
```
`collect` must match re-read `items` to `topic["sources"]` by `key` and stop with a reported error when a picked item is missing or the collected story is under 90 words. The exact error type and the values of `fetched` and `rule` are unresolved; see Open questions.

### `shows/tech-daily/safemode/timing.py`
The approved design requires these exported names, at 2.6 words a second:
```text
tokens
beat_seconds
speech_seconds
line_seconds
timeline
apply_timing
clock
```
The approved design does not give their parameters or return types; see Open questions.

### `shows/tech-daily/safemode/numbers.py`
```python
def numbers(text: str) -> set[int | float]
def invented(text: str, known: set[int | float]) -> list[int | float]
```

### `shows/tech-daily/safemode/write.py`
```python
def check(script: dict, facts: dict) -> tuple[list[str], list[str]]
```
`check` validates the script schema, timing, segment and line counts, moods, hook, `end_card`, the four card types and optional buttons, every viewer-visible number, and `BORROWED` phrases. The content of the second return value, `names`, is unresolved; see Open questions.

### `shows/tech-daily/safemode/__main__.py`
```python
def main(argv: list[str] | None = None) -> int
```
`main` gains the `write` subcommand in addition to the existing `find` and `pick`. The exact `write` arguments and output paths are unresolved; see Open questions.

### Episode files
```text
shows/tech-daily/episodes/2026-12-22-pilot/facts.json
shows/tech-daily/episodes/2026-12-22-pilot/script.json
```
`script.json` is hand-written, follows the approved script shape, passes `check`, and is the prompt’s example.

## Out of scope
- Voice generation, audio files, on-screen card rendering, video assembly or posting.
- Other languages.
- Real people’s voices or faces.
- Committing `.mp4` or `.wav` files.
- Any change to `shows/sports-daily`, `bounce-back.yml` or `vdlc-book.yml`.
- Importing, reading or changing `shows/sports-daily` code from the new package.
- New feed sources or opening article pages.
- Changing existing Safe Mode `find` and `pick` behaviour.

## Open questions
- The design does not define `facts.collect`’s `fetched` and `rule` values. Assumed `fetched` is an ISO-8601 UTC string for when the feeds were re-read, and `rule` is the advertising-safety rule statement the episode was checked against.
- The `write` command’s arguments and output paths are not named. Assumed it reads the pick file produced by `pick` and writes `facts.json` and `script.json` under the folder named by the pick file’s `episode`.
- The 90-word stop is assumed to apply to the collected `story` text as a whole, not to each item separately.
- The reporting mechanism for missing items or a short story is not specified. Assumed `facts.collect` raises `ValueError` naming the missing keys, matching the existing CLI’s `ValueError` handling.
- The second return value of `check` is named `names` but its contents are not defined. Assumed it lists the field paths that produced problems.
- The script’s card discriminator field is not shown. The approved design names the card types and card fields, but not the field that carries the type; this must be fixed before implementation.
- The timing function signatures, `timeline`/`apply_timing` return shapes, `beat` units and `clock` format are not given. Assumed for planning: `tokens(text) -> int`, `beat_seconds(beat) -> float`, `speech_seconds(tokens) -> float`, `line_seconds(line) -> float`, `timeline(script) -> list[dict]`, `apply_timing(script) -> dict`, and `clock(seconds) -> str` formatted as `M:SS`.
- “Letters” in the card limits is assumed to mean the length of the string field, including spaces and punctuation.
- The prompt-builder function is not named in the approved design. Assumed it is internal to `write.py` and accepts the facts, topic and pilot example.
- The exact series names covered by “either series’ name” in `BORROWED` are not written in the approved design. Assumed they are the two series associated with Moss and Sheldon and must be added to the `BORROWED` check.
- Adding `write` to `argparse` changes `safemode --help` from `{find,pick}` to include `write`, which conflicts with the existing `test_help_lists_exactly_find_and_pick`. Assumed that test’s expected help set is updated to `{find,pick,write}` while `find` and `pick` behaviour stays unchanged.
