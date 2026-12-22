<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@85247bb -->
## Summary

Safe Mode gains a `write` command that turns a picked topic into a checked Norbert script, with facts re-read from the feeds, timing at 2.6 words a second, number checks, card and script checks, and up to three prompt attempts. It also adds the approved pilot as exact copies of `docs/safe-mode/pilot/facts.json` and `docs/safe-mode/pilot/script.json`, locked by the new number and write tests.

## Behaviour

1. Given a picked topic file and a root, when `python -m safemode write --pick topic.json --root shows/tech-daily/episodes` runs with a script for which `write.check` reports no problems, then it writes `<root>/<episode>/facts.json`, `<root>/<episode>/script.json` and `<root>/<episode>/check.json`, where `check.json` has exactly `problems`, `names`, `seconds` and `tries`.
2. Given the same `write` command, when no script passes `write.check` within three tries, then it creates no `<root>/<episode>` directory and exits 1.
3. Given a topic and feed items, when `facts.collect(topic, items)` runs, then it returns a dict with `fetched`, `rule`, `story`, `sources` and `sections`; each `sources` entry has `title` and `url`; each `sections` entry has `title` and `lines`.
4. Given picked items that still exist in the supplied feed items, when `facts.collect` runs, then it returns one section per picked item, titled `<source>: <title> (<day>)`, using the item re-read from the feeds by key.
5. Given a picked item key that is no longer in the supplied feed items and remaining section lines total at least 90 words, when `facts.collect` runs, then the missing key is reported and that item is omitted from `sources` and `sections`.
6. Given one or more picked item keys are gone and the collected section lines total under 90 words, when `write` runs, then it names the missing items, creates no episode folder and exits 1.
7. Given a pick topic with `title`, `why`, `angle`, `hook`, `joke` and optionally `note`, when `facts.collect` runs, then `story` contains those fields and contains `note` only when the topic has one.
8. Given a string, when `timing.tokens(text)` runs, then it returns the string's words as a list; for empty text it returns an empty list.
9. Given a beat, when `timing.beat_seconds(beat)` runs, then `""` returns 0.0; `big`, `applause` and `cheer` return 2.2; `trombone` and `dial-up` return 1.9; `laugh` and `groan` return 1.6; any other non-empty beat returns 1.2.
10. Given a line, when `timing.speech_seconds(line)` runs, then it returns the line's `speech` value when present, otherwise `len(tokens(line["text"])) / 2.6`; empty text returns 0.0.
11. Given a line, when `timing.line_seconds(line)` runs, then it returns `speech_seconds(line) + 0.35 + beat_seconds(line.get("beat", ""))`.
12. Given a script, when `timing.timeline(script)` runs, then it returns a list of dicts with `index`, `segment`, `line`, `start` and `seconds`, with 0.4 seconds between segments.
13. Given a folder containing `timing.json`, when `timing.apply_timing(folder, script)` runs, then it returns the script with `speech`, `voice_file` and `parts` copied from `timing.json` into the matching lines; given no `timing.json`, it returns `None` and leaves the script unchanged.
14. Given 65 seconds, when `timing.clock(65)` runs, then it returns `"1:05"`.
15. Given text containing comma or decimal figures, `k`/`m`/`bn`/`trillion`, currency, number words up to trillions, ordinals from `first` to `ninety-ninth`, `half a million`, `4K` or `50m`, when `numbers.numbers(text)` runs, then the returned set contains the corresponding numeric values, including both written and scaled values for `4K` and `50m`.
16. Given text containing 0, 1, 2 or 3 and a known set that does not contain them, when `numbers.invented(text, known)` runs, then it reports none of 0–3; given a number above 3 not in `known`, then it reports that number; given a number in `known`, then it does not report it.
17. Given a script and facts, when `write.check(script, facts)` runs, then it returns `(problems, names)`, where `names` lists capitalised words not found in the facts and those names never appear in `problems` only because they are names.
18. Given a script whose `hook` is over 40 letters, when `write.check` runs, then it returns at least one problem.
19. Given a script whose `end_card` is outside 1–3 lines, when `write.check` runs, then it returns at least one problem.
20. Given a script whose timed length is outside 120–185 seconds, when `write.check` runs, then it returns at least one problem.
21. Given a script with other than 6–9 `segments`, any segment with other than 1–4 `lines`, or any line with a mood outside `happy`, `excited`, `shock` and `deadpan`, when `write.check` runs, then it returns at least one problem.
22. Given a line with a present `beat` that is a number, when `write.check` runs, then it returns at least one problem.
23. Given a line with a present `beat` that contains none of `laugh`, `applause`, `cheer`, `groan`, `gasp`, `rimshot`, `trombone`, `error chime` or `dial-up`, when `write.check` runs, then it returns at least one problem.
24. Given a line with no `beat` key, when `write.check` runs, then it does not return a beat problem for that line.
25. Given a script containing `bazinga`, `have you tried turning it off and on`, `that's my spot`, `Moss`, `Sheldon`, or either series' name, when `write.check` runs, then it returns a `BORROWED` problem.
26. Given a card whose `type` is not `title`, `stat`, `list` or `versus`, or whose text exceeds the approved limits (`title`: title 28, subtitle 80; `stat`: title 28, big 7, label 60; `list`: title 28, 2–4 items of 30; `versus`: title 28, left and right name 14, value 7), when `write.check` runs, then it returns at least one problem.
27. Given any card with an optional `button` longer than 14 letters, when `write.check` runs, then it returns at least one problem.
28. Given a script field with the wrong type, when `write.check` runs, then it returns a problem and does not raise.
29. Given a number greater than 3 in viewer-visible script text, including `logline`, line `text`, card text and `button`, when that number is not present in `facts["sections"]` and `write.check` runs, then it returns a problem; numbers 0, 1, 2 and 3 never cause this problem; a number present only in `facts["story"]` is not treated as known.
30. Given a `write` run, when it asks the model for a script, then the prompt includes the approved Norbert, safety, facts and craft rules, uses `shows/tech-daily/episodes/2026-12-22-pilot` as the example, and each retry includes the previous `problems`.
31. Given a `write` run, when the model keeps returning a script that fails `write.check`, then the command makes at most three model attempts and then stops.
32. Given the repository, when `shows/tech-daily/episodes/2026-12-22-pilot/facts.json` and `script.json` are compared with `docs/safe-mode/pilot/`, then they are exact copies, `write.check` on them returns no problems, and no other pilot folder is created.
33. Given `test_safe_mode_numbers.py` and `test_safe_mode_write.py`, when pytest runs with no network, secrets or model files, then both pass.
34. Given the completed change, when `ruff check shows` runs, then it exits 0.
35. Given the existing Safe Mode tests, when they run, then they pass and the existing `find` and `pick` outputs are unchanged.

## Interfaces

**`shows/tech-daily/safemode/facts.py`**

```python
def collect(topic: dict, items: list[dict]) -> dict
```

Returns:

```python
{
    "fetched": str,
    "rule": str,
    "story": dict,
    "sources": [{"title": str, "url": str}],
    "sections": [{"title": str, "lines": list[str]}],
}
```

`story` carries the pick's `title`, `why`, `angle`, `hook`, `joke`, and `note` when present.

**`shows/tech-daily/safemode/timing.py`**

```python
def tokens(text: str) -> list[str]
def beat_seconds(beat: str) -> float
def speech_seconds(line: dict) -> float
def line_seconds(line: dict) -> float
def timeline(script: dict) -> list[dict]
def apply_timing(folder: Path, script: dict) -> dict | None
def clock(seconds: float) -> str
```

`timeline` returns dicts with `index`, `segment`, `line`, `start` and `seconds`. `Path` is `pathlib.Path`.

**`shows/tech-daily/safemode/numbers.py`**

```python
def numbers(text: str) -> set
def invented(text: str, known: set[int | float]) -> list[int | float]
```

**`shows/tech-daily/safemode/write.py`**

```python
def check(script: dict, facts: dict) -> tuple[list[str], list[str]]
```

`check.json` written by the command has:

```python
{
    "problems": list[str],
    "names": list[str],
    "seconds": float,
    "tries": int,
}
```

The approved forbidden phrase set is named `BORROWED`; its literal series names are not shown in the approved design and are listed under Open questions.

**`shows/tech-daily/safemode/__main__.py`**

Existing `main(argv: list[str] | None = None) -> int` gains the `write` subcommand with required arguments:

- `--pick`: `pathlib.Path`
- `--root`: `pathlib.Path`

Exit status is `0` on a passing run and `1` when no passing set exists.

**Data and test files**

- Add exact copies at `shows/tech-daily/episodes/2026-12-22-pilot/facts.json` and `shows/tech-daily/episodes/2026-12-22-pilot/script.json`, copied from `docs/safe-mode/pilot/`.
- Add `shows/tech-daily/tests/test_safe_mode_numbers.py`.
- Add `shows/tech-daily/tests/test_safe_mode_write.py`.

## Out of scope

- Voice generation.
- On-screen card rendering.
- Video assembly or posting.
- Other languages.
- Real people's voices or faces.
- Committing `.mp4` or `.wav` files.
- Hand-writing or generating a new pilot script; the pilot is only the approved copy.
- Any change to `shows/sports-daily`, `bounce-back.yml` or `vdlc-book.yml`.
- Changing existing `find` and `pick` behaviour beyond adding `write`.
- Adding or upgrading dependency pins before piece 5.

## Open questions

- The approved design says `BORROWED` includes “either series' name” but does not show the literal series names; assumption: the names are the two series implied by `Moss` and `Sheldon`, otherwise those exact strings must be supplied.
- The approved design does not name the prompt builder in `write.py` or its signature; assumption: it stays internal and is tested through the `write` command with a fake `llm.chat_json`.
- `facts.collect` does not define how `fetched` and `rule` are derived; assumption: `fetched` is the feed-read time as a string and `rule` is the ad-safety rule statement as a string, matching the pilot facts file.
- The design says missing items are reported and an under-90-word collected set stops, but does not define the report channel or the exit code; assumption: the `write` command prints missing item keys to stderr, writes no episode folder, and exits 1 when collected section lines total under 90 words.
- “Under 90 words in all” is assumed to count words in `sections[*]["lines"]` only, not section titles or `story`.
