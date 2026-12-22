<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@5355ac6 -->
## Approach
Add three pure modules (`timing`, `numbers`, `facts`) and a `write` module that checks and drives script generation, then wire a hidden `write` subcommand into the existing CLI and add the approved pilot as exact copies. Everything stays inside `shows/tech-daily/safemode/`; the existing `find`/`pick` behaviour and help text stay unchanged.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m safemode write --pick topic.json --root shows/tech-daily/episodes` turns a picked story into a script whose fields are checked against the facts and writes `facts.json`, `script.json` and `check.json` (`problems`, `names`, `seconds`, `tries`) in `<root>/<episode>`; with no passing set it leaves no folder and ends with 1, every text a viewer sees — logline and buttons included — is checked for numbers, and 0–3 are free. | 1, 2, 6, 29, 30, 31 | Phase 4 |
| `facts.py` returns `fetched`, `rule`, `story`, `sources` and `sections`, one section per picked item titled `<source>: <title> (<day>)`, re-read from the feeds by key; under 90 words in all it stops and names the missing items. | 3, 4, 5, 6, 7 | Phase 2; Phase 4 |
| `timing.py` computes tokens, beat, speech, line and clock values at 2.6 words a second; `numbers.py` recognizes comma/decimal figures, `k/m/bn/trillion`, currency, number words up to trillions, ordinals first to ninety-ninth, “half a million”, and both written and scaled forms of “4K” and “50m”, while flagging invented numbers. | 8, 9, 10, 11, 12, 13, 14, 15, 16 | Phase 1 |
| `write.py`'s `check` returns problems and names (capitalised words not found in the facts, never a problem); it checks the four card types (`title`, `stat`, `list`, `versus`) and their optional joke-answer button, rejects card text over the approved letter limits, reports wrong field types as problems instead of crashing, rejects scripts with a hook over 40 letters or an end card outside 1–3 lines, outside 120–185 seconds, with other than 6–9 segments of 1–4 lines in the four moods, or with a `BORROWED` phrase; a line's `beat` is words, never a number, must contain one of `BEATS`, and is absent when there is no beat; its prompt carries the approved Norbert, safety, facts and craft rules and makes up to 3 tries, sending problems back. | 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31 | Phase 3; Phase 4 |
| `episodes/2026-12-22-pilot/` has `facts.json` and `script.json` that are exact copies of `docs/safe-mode/pilot/`, passes `check` with no problems, is the prompt's example, and no other pilot is written; `test_safe_mode_numbers.py` and `test_safe_mode_write.py` pass with no network, secrets or model files, and `ruff check shows` stays clean. | 30, 32, 33, 34 | Phase 4 |
| The existing tests still pass. | 35 | Phase 4 |

## Phase 1: Timing and number helpers

<!-- phase: 1 -->
<!-- targets: shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_numbers.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, docs/safe-mode/pilot/facts.json, docs/safe-mode/pilot/script.json -->

**Goal:** `timing.py` and `numbers.py` return the exact timing values and number sets the approved spec describes, proved by one offline test file.

**Changes:**
- `shows/tech-daily/safemode/timing.py`: create with `from __future__ import annotations`, `import json`, `from pathlib import Path`.
  - `def tokens(text: str) -> list[str]`: return `text.split()` when `text` is truthy, else `[]`.
  - `def beat_seconds(beat: str) -> float`: `""` returns `0.0`; casefold the beat and return `2.2` if it contains `big`, `applause` or `cheer`; `1.9` if it contains `trombone` or `dial-up`; `1.6` if it contains `laugh` or `groan`; otherwise `1.2`.
  - `def speech_seconds(line: dict) -> float`: if `"speech"` is present and not `None`, return `float(line["speech"])`; otherwise return `len(tokens(line.get("text", ""))) / 2.6`. Empty text returns `0.0`.
  - `def line_seconds(line: dict) -> float`: return `speech_seconds(line) + 0.35 + beat_seconds(line.get("beat", ""))`.
  - `def timeline(script: dict) -> list[dict]`: iterate `script.get("segments", [])`; add `0.4` before every segment after the first; for each line append `{"index": overall_index, "segment": segment_index, "line": line_index, "start": current, "seconds": line_seconds(line)}`; advance `current` by `seconds`; use 0-based `index`, `segment` and `line`.
  - `def apply_timing(folder: Path, script: dict) -> dict | None`: read `folder / "timing.json"`; if absent return `None` and do not mutate `script`; if present, accept either a list or `{"lines": [...]}`; copy `speech`, `voice_file` and `parts` from the matching entry into each script line, matching by `entry["index"]` when present else by line order; return the mutated script.
  - `def clock(seconds: float) -> str`: use `total = int(seconds)`, return `f"{total // 60}:{total % 60:02d}"`.
- `shows/tech-daily/safemode/numbers.py`: create with `from __future__ import annotations`, `import re`.
  - `def numbers(text: str) -> set`: return a set of `int | float` values found in `text`.
  - Recognize plain figures with optional commas and decimals, e.g. `1,234`, `3.5`, `80`.
  - Recognize scaled suffixes `k`, `m`, `bn`, `billion`, `trillion`, case-insensitively, e.g. `4K`, `50m`, `1.2bn`, `2 trillion`; add both the written base value and the scaled value for every scaled match, so `4K` adds `4` and `4000`, and `50m` adds `50` and `50_000_000`.
  - Recognize currency symbols before figures, e.g. `$80`, `£5`, `€10`; add the figure.
  - Recognize English number words from zero through trillions, including `twenty-one`, `one hundred and five`, `two million`, using a small token parser with `ones`, `tens`, `hundred`, `thousand`, `million`, `billion`, `trillion`, and skipping `and`.
  - Recognize ordinals from `first` through `ninety-ninth`, including hyphenated compounds such as `twenty-first` and `ninety-ninth`.
  - Recognize `half a million` case-insensitively and add `500000`.
  - `def invented(text: str, known: set[int | float]) -> list[int | float]`: return `sorted(value for value in numbers(text) if value > 3 and value not in known)`.
- `shows/tech-daily/tests/test_safe_mode_numbers.py`: create with `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, `from safemode import numbers, timing`, and pytest.
  - `test_tokens_and_beat_words`: prove spec 8 and 9; assert `timing.tokens("") == []`, `timing.tokens("one two") == ["one", "two"]`, and every `beat_seconds` mapping from the spec.
  - `test_speech_and_line_seconds`: prove spec 10 and 11; assert the `speech` override wins, empty text gives `0.0`, and `line_seconds` equals `speech_seconds + 0.35 + beat_seconds`, using `pytest.approx`.
  - `test_timeline_and_clock`: prove spec 12 and 14; build a two-segment script, assert entries have exactly `index`, `segment`, `line`, `start`, `seconds`, assert starts include the `0.4` gap, and assert `timing.clock(65) == "1:05"`.
  - `test_apply_timing_copies_and_returns_none`: prove spec 13; write `tmp_path / "timing.json"` as `{"lines": [{"index": 0, "speech": 1.5, "voice_file": "a.wav", "parts": [1, 2]}]}`, assert fields copied, then remove the file and assert `None` with the script unchanged.
  - `test_numbers_recognizes_figures_scales_currency_words_ordinals_and_half`: prove spec 15; assert the returned set contains `1234`, `3.5`, `80`, `4`, `4000`, `50`, `50_000_000`, `21`, `99`, `500000`, and `2_000_000_000_000`.
  - `test_invented_frees_zero_to_three_and_known`: prove spec 16; assert `numbers.invented("0 1 2 3 4 5", set()) == [4, 5]` and `numbers.invented("80 99", {80}) == [99]`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_tokens_and_beat_words`: proves spec 8 and 9 with direct assertions; no fixtures beyond pytest.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_speech_and_line_seconds`: proves spec 10 and 11 with `pytest.approx`; no teardown needed.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_timeline_and_clock`: proves spec 12 and 14 with exact dictionary keys and the `0.4` segment gap.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_apply_timing_copies_and_returns_none`: proves spec 13 with `tmp_path`; no background threads or servers.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_recognizes_figures_scales_currency_words_ordinals_and_half`: proves spec 15.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_invented_frees_zero_to_three_and_known`: proves spec 16.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_numbers.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Facts collection

<!-- phase: 2 -->
<!-- targets: shows/tech-daily/safemode/facts.py, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, docs/safe-mode/pilot/facts.json, docs/safe-mode/pilot/script.json -->

**Goal:** `facts.collect(topic, items)` returns the approved facts shape, re-reads picked items by key, and reports keys that disappeared.

**Changes:**
- `shows/tech-daily/safemode/facts.py`: create with `from __future__ import annotations`, `import datetime as dt`, `import sys`.
  - `RULE = "Every number, name and claim in the script comes from the sections below."`
  - `def _day(value: object) -> str`: return `str(value)[:10]` when truthy, else `""`.
  - `def _now() -> str`: return `dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")`.
  - `def collect(topic: dict, items: list[dict]) -> dict`: build `by_key = {item["key"]: item for item in items if isinstance(item, dict) and item.get("key")}`.
    - Build `story` from `topic` with keys `title`, `why`, `angle`, `hook`, `joke` always present, using `topic.get(key, "")`; include `note` only when `"note" in topic`.
    - For each source in `topic.get("sources", [])`, read `key = source.get("key")`. If `key` is absent from `by_key`, print `missing item: <key>` to `sys.stderr` and omit it.
    - For each found item, append `{"title": item["title"], "url": item["url"]}` to `sources`.
    - Append `{"title": f'{item["source"]}: {item["title"]} ({_day(item.get("date"))})', "lines": list(item.get("text", []))}` to `sections`.
    - Return exactly `{"fetched": _now(), "rule": RULE, "story": story, "sources": sources, "sections": sections}`.
- `shows/tech-daily/tests/test_safe_mode_write.py`: create with `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, `from safemode import facts`, and pytest. Add helpers `item(...)` and `topic(...)` that build real feed-item dictionaries with `key`, `source`, `section`, `title`, `date`, `url`, `text`, `points`, `comments`.
  - `test_collect_returns_shape_and_re_reads_items_by_key`: prove spec 3 and 4; pass a stale topic title and a newer item title, assert exact top-level keys, `sources[0]["title"]`/`url`, and `sections[0]["title"] == "Ars Technica: New title (2026-12-21)"` with lines from the item.
  - `test_collect_omits_and_reports_missing_key`: prove spec 5; pass one missing key and assert the key appears in `capsys.readouterr().err`, while `sources` and `sections` contain only found items.
  - `test_collect_story_fields_and_optional_note`: prove spec 7; assert the five story fields are always present, `note` appears only when supplied.
  - `test_collect_rule_and_fetched`: prove spec 3; assert `rule` equals the exact `RULE` string and `fetched` matches `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z$`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_returns_shape_and_re_reads_items_by_key`: proves spec 3 and 4 with real feed-item field names.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_omits_and_reports_missing_key`: proves spec 5 with `capsys`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_story_fields_and_optional_note`: proves spec 7.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_rule_and_fetched`: proves spec 3 and the fixed pilot rule text.
- [ ] No test starts a server, uses the network, reads secrets or writes model files.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Script checker

<!-- phase: 3 -->
<!-- targets: shows/tech-daily/safemode/write.py, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: shows/tech-daily/safemode/facts.py, shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, docs/safe-mode/pilot/facts.json, docs/safe-mode/pilot/script.json -->

**Goal:** `write.check(script, facts)` returns `(problems, names)` for every approved script, card, beat, mood and number rule and never raises on wrong field types.

**Changes:**
- `shows/tech-daily/safemode/write.py`: create with `from __future__ import annotations`, `import re`, `from . import numbers, timing`.
  - Constants: `MOODS = {"happy", "excited", "shock", "deadpan"}`; `BEATS = ("laugh", "applause", "cheer", "groan", "gasp", "rimshot", "trombone", "error chime", "dial-up")`; `BORROWED = ("bazinga", "have you tried turning it off and on", "that's my spot", "moss", "sheldon", "the it crowd", "the big bang theory")`; `CARD_LIMITS = {"title": {"title": 28, "subtitle": 80}, "stat": {"title": 28, "big": 7, "label": 60}, "list": {"title": 28}, "versus": {"title": 28}}`.
  - `def check(script: dict, facts: dict) -> tuple[list[str], list[str]]`: if `script` is not a dict, return `(["script must be an object"], [])`.
  - Append problems for wrong top-level `title`, `logline` and `end_card` types. Accept `end_card` as a list of strings; also accept a string and treat `splitlines()` as lines. Require 1–3 non-empty lines.
  - Validate `segments` is a list of 6–9 dictionaries. For each segment, validate `name` string, `hook` string of at most 40 characters, `card` dictionary, and `lines` list of 1–4 dictionaries.
  - For each line, validate `text` string, `mood` in `MOODS`, optional `direction` string, and optional `beat`: absent means no beat problem; present non-string or number adds `"beat must be words, not a number"`; present string must contain one of `BEATS` case-insensitively or add `"beat must contain one of BEATS"`.
  - Validate cards: unknown `type` adds a problem; required fields must be strings and within `CARD_LIMITS`; `list` requires a list of 2–4 strings of at most 30 characters each; `versus` requires `left` and `right` dictionaries with `name` at most 14 and `value` at most 7. Any card may have optional `button` string at most 14 characters.
  - Compute timed length defensively by walking valid segments and lines and summing `timing.line_seconds(line)` with `0.4` between segments; append a problem unless `120 <= seconds <= 185`.
  - Build known numbers only from `facts.get("sections", [])`, recursively collecting strings from section titles and lines through `numbers.numbers`. Do not use `facts["story"]` for known numbers.
  - Collect viewer-visible strings: script `title`, `logline`, `end_card` lines, each segment `hook`, all card text (`title`, `subtitle`, `big`, `label`, `items`, `left`/`right` `name`/`value`, `button`), and each line `text`. For each string, call `numbers.invented(text, known)` and append `f"{label}: number {value} is not in the facts"` for each returned value. Values `0`, `1`, `2` and `3` are never reported.
  - Check every script string case-insensitively for `BORROWED`; use word-boundary regex for one-word entries and substring for phrases. Append `BORROWED` problem messages.
  - Build `names` from capitalised words in script strings using `re.findall(r"\b[A-Z][A-Za-z'’-]*\b", text)`, deduplicate in first-seen order, and keep only words not found in the facts text. Never add a name to `problems` solely because it is a name.
  - Ensure all validations use `isinstance`/`try` so wrong types add problems and do not raise.
- `shows/tech-daily/tests/test_safe_mode_write.py`: extend with helpers `valid_script()` and `valid_facts()`.
  - `valid_script()` returns a 6-segment, 4-line-per-segment script with 12-word line text, no beats, valid cards, `hook = "A short hook"`, `end_card = ["The end"]`, and timed length above 120 seconds.
  - `test_check_accepts_valid_script_without_problems`: prove spec 17 base case; assert `check(...)[0] == []` and names is a list.
  - `test_check_names_are_not_problems`: prove spec 17; facts mention `Strava`, script line mentions `Norbert` and `Strava`; assert `"Norbert"` in names and no problem is only about `Norbert`.
  - `test_check_hook_and_end_card_limits`: prove spec 18 and 19; mutate hook to 41 characters, then empty and four-line end cards.
  - `test_check_timed_length`: prove spec 20; shorten all lines to 8 words and assert a length problem.
  - `test_check_segments_lines_moods`: prove spec 21; use 5 segments, a 0-line segment, a 5-line segment, and mood `"sad"`.
  - `test_check_beats_are_words_and_allowed`: prove spec 22, 23 and 24; `beat=1` and `beat="silly"` add problems, a line without `beat` does not add a beat problem.
  - `test_check_borrowed_phrases`: prove spec 25; inject `bazinga`, `Moss`, and `The Big Bang Theory`; assert problems contain `BORROWED`.
  - `test_check_cards_and_button_limits`: prove spec 26 and 27; invalid type, over-limit title, stat `big`, one-item list, over-limit versus name, and 15-letter button.
  - `test_check_wrong_types_do_not_raise`: prove spec 28; set `segments` to a string, line `text` to an int, card `title` to an int, and `end_card` to a dict; assert `check` returns problems without raising.
  - `test_check_numbers_use_sections_only_and_free_zero_to_three`: prove spec 29; facts sections contain `80`, story contains `99`, line text contains `80 99 0 1 2 3`; assert `99` is a problem, `80` and `0`–`3` are not number problems, and card/logline/button numbers are checked.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_accepts_valid_script_without_problems`: proves the valid script shape and spec 17 base case.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_names_are_not_problems`: proves names are reported only in `names`, never only as a problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_hook_and_end_card_limits`: proves spec 18 and 19.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_timed_length`: proves spec 20.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_segments_lines_moods`: proves spec 21.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_beats_are_words_and_allowed`: proves spec 22, 23 and 24.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_borrowed_phrases`: proves spec 25.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_cards_and_button_limits`: proves spec 26 and 27.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_wrong_types_do_not_raise`: proves spec 28.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_numbers_use_sections_only_and_free_zero_to_three`: proves spec 29.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Prompt, CLI, pilot and final checks

<!-- phase: 4 -->
<!-- targets: shows/tech-daily/safemode/write.py, shows/tech-daily/safemode/__main__.py, shows/tech-daily/episodes/2026-12-22-pilot/facts.json, shows/tech-daily/episodes/2026-12-22-pilot/script.json, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: shows/tech-daily/safemode/facts.py, shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, docs/safe-mode/pilot/facts.json, docs/safe-mode/pilot/script.json -->

**Goal:** `python -m safemode write` produces a checked episode folder only after a passing script, the approved pilot is an exact copy and the prompt’s example, and the new and existing tests plus Ruff pass offline.

**Changes:**
- `shows/tech-daily/safemode/write.py`: extend the phase-3 module.
  - Add imports `from pathlib import Path`, `from . import feeds, llm`.
  - Add `PILOT = Path(__file__).resolve().parents[1] / "episodes" / "2026-12-22-pilot" / "script.json"`.
  - Add `def build_prompt(facts: dict, example: dict, problems: list[str] | None = None) -> str`: include the approved Norbert character, safety rule, facts rule and craft rule; include `json.dumps(facts, indent=2, ensure_ascii=False)` and `json.dumps(example, indent=2, ensure_ascii=False)`; name the pilot path `shows/tech-daily/episodes/2026-12-22-pilot/script.json` as the example; include the exact strings `Norbert`, `Safe for advertising`, `Hacker News is "someone online"`, `yes/no question`, and `Never put numbers in his rules`. On retry, append `Previous problems:` and each problem line.
  - Add `def length(script: dict) -> float`: return the last `start + seconds` from `timing.timeline(script)` when possible, else `0.0`.
  - Add `def run(pick: Path, root: Path) -> int`: read the pick JSON; require `episode` and `topic`; call `feeds.read()`; call `facts.collect(topic, items)`; count words in `facts["sections"][*]["lines"]` only. If fewer than 90 words, print `missing items: ...` for picked source keys absent from the fetched items (and `not enough facts` when none are missing) to `sys.stderr`, create no folder, and return `1`.
  - Load the pilot example from `PILOT`. For `tries in range(1, 4)`, call `build_prompt(facts, example, problems if tries > 1 else None)` and `llm.chat_json(prompt)`. Coerce non-dict answers to `{}`; call `check(script, facts)`. Stop on no problems. After three failures, print the final problems to `sys.stderr`, create no folder, and return `1`.
  - On success, create `root / episode` with parents, write `facts.json`, `script.json` and `check.json` using `json.dumps(..., indent=2, ensure_ascii=False) + "\n"`. `check.json` has exactly `{"problems": [], "names": names, "seconds": length(script), "tries": tries}`. Return `0`.
- `shows/tech-daily/safemode/__main__.py`: add `def _write(pick: Path, root: Path) -> int: return writer.run(pick, root)` using `from . import write as writer`.
  - Register a `write` subparser with `help=argparse.SUPPRESS`, required `--pick` and `--root` arguments of type `Path`.
  - Preserve the existing top-level help text exactly by setting the subparsers’ `metavar` to `"{find,pick}"` after registering `write`, so `test_help_lists_exactly_find_and_pick` still sees only `find` and `pick`.
  - Dispatch `if args.command == "write": return _write(args.pick, args.root)`.
- `shows/tech-daily/episodes/2026-12-22-pilot/facts.json`: create as an exact byte copy of `docs/safe-mode/pilot/facts.json`.
- `shows/tech-daily/episodes/2026-12-22-pilot/script.json`: create as an exact byte copy of `docs/safe-mode/pilot/script.json`.
- `shows/tech-daily/tests/test_safe_mode_write.py`: extend with command and pilot tests.
  - `test_pilot_is_exact_copy_and_check_clean`: prove spec 32; compare `read_bytes()` for both pilot files against `docs/safe-mode/pilot/`, assert `write.check(facts, script)[0] == []`, and assert the only folder under `shows/tech-daily/episodes` is `2026-12-22-pilot`.
  - `test_write_command_writes_three_files_and_check_json`: prove spec 1 and 30; monkeypatch `safemode.feeds.read` to return one item with at least 90 words of text, monkeypatch `safemode.llm.chat_json` to return `valid_script()` and record the prompt; call `main(["write", "--pick", str(pick), "--root", str(root)])`; assert exit `0`, three files exist, `check.json` keys are exactly `problems`, `names`, `seconds`, `tries`, and `tries == 1`; assert the prompt contains the pilot path and Norbert/safety/facts/craft strings.
  - `test_write_command_retries_three_times_with_problems`: prove spec 30 and 31; make `chat_json` return an invalid empty dict three times and record prompts; assert exit `1`, no episode folder, exactly three prompts, and prompts 2 and 3 contain the previous problems text.
  - `test_write_stops_under_90_words_and_names_missing`: prove spec 6; make the fetched items omit the picked key and keep section words under 90; assert exit `1`, no folder, and `capsys.readouterr().err` contains the missing key.
  - `test_prompt_has_rules_and_example`: prove spec 30; call `build_prompt(facts, example, ["a previous problem"])`; assert it contains `Norbert`, `Safe for advertising`, `Hacker News is "someone online"`, `yes/no question`, the pilot path, and `a previous problem`.
- No production dependency is added; all new code uses the standard library and existing `pytest`/`ruff` tooling.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_pilot_is_exact_copy_and_check_clean`: proves spec 32, including exact bytes and no other pilot folder.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_command_writes_three_files_and_check_json`: proves spec 1 and 30, including the exact `check.json` keys and one model try.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_command_retries_three_times_with_problems`: proves spec 30 and 31, including three attempts, previous problems in later prompts, and no folder on failure.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_stops_under_90_words_and_names_missing`: proves spec 6, including stderr naming and no folder.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_prompt_has_rules_and_example`: proves spec 30 prompt contents.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py` still passes unchanged, proving spec 35 and the exact help list.
- [ ] `ruff check shows` exits 0.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v
python -m pytest shows/tech-daily/tests/test_safe_mode_cli.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Number parsing may over-report written bases for scaled values or miss word ordinals; Phase 1’s `test_numbers_recognizes_figures_scales_currency_words_ordinals_and_half` and `test_invented_frees_zero_to_three_and_known` catch it.
- `apply_timing` JSON shape is not shown in the approved snippets; Phase 1 accepts both a list and `{"lines": [...]}` and tests the `{"lines": [...]}` form, with the assumption listed below.
- Missing item reporting could be duplicated between `facts.collect` and `write.run`; Phase 2 checks `facts.collect` stderr, and Phase 4 checks the command’s stderr still names the key.
- `write.check` could be too strict and reject the approved pilot; Phase 4’s byte-for-byte pilot test plus `check(...)[0] == []` catches it.
- `write.check` could crash on malformed model output; Phase 3’s wrong-type test catches it.
- The command could create an episode folder before a passing script; Phase 4’s retry and under-90-word tests assert the folder is absent on failure.
- Adding `write` could break `test_help_lists_exactly_find_and_pick`; Phase 4 hides it from top-level help, preserves `{find,pick}`, and reruns `test_safe_mode_cli.py`.
- The pilot copy could drift from the approved source; Phase 4 compares bytes in both directions by file content.

## Open questions
- `BORROWED` says “either series’ name” but the approved design does not print the literal names. Assumption: the two names are `The IT Crowd` and `The Big Bang Theory`, matching the `Moss`/`Sheldon` examples.
- The prompt builder is not named in the approved interface. Assumption: it stays internal to `write.py` as `build_prompt(facts, example, problems=None)` and is tested through direct calls and a fake `llm.chat_json`.
- `facts.collect` does not define `fetched` or `rule` derivation. Assumption: `fetched` is a UTC feed-read timestamp string like `2026-12-22T13:08Z`, and `rule` is the exact pilot sentence `Every number, name and claim in the script comes from the sections below.`
- The approved docs do not define the missing-item report channel or the under-90-word exit. Assumption: `facts.collect` prints `missing item: <key>` to stderr; `write.run` prints the missing keys and `not enough facts` to stderr, creates no folder, and exits 1.
- “Under 90 words in all” is assumed to count only `sections[*]["lines"]`, not section titles or `story`.
- The approved snippets do not show the `timing.json` shape. Assumption: `apply_timing` accepts either a list of line objects or `{"lines": [...]}`, matching by `index` when present else by line order.
- The approved snippets do not show the pilot script’s exact `end_card` field type. Assumption: `check` accepts a list of strings and also a single string split into lines, while still rejecting other field types.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/007-safe-mode-piece-2-norbert-s/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/007-safe-mode-piece-2-norbert-s`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

