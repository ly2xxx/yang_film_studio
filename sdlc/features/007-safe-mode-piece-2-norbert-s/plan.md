<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode.md#rules-for-every-piece,docs/safe-mode.md#facts-the-plan-must-not-guess,docs/safe-mode.md#done,docs/safe-mode.md#piece-2@6b8bae2 -->
## Approach
Add the four small `safemode` modules as separate, testable pieces: `numbers.py`, `timing.py`, `facts.py` and `write.py`; wire `write` into the existing CLI; add the pilot episode with hand-written facts and script; and lock every rule with in-process pytest tests that use fake feeds and fake model output. Reuse `feeds.read` and `llm.chat_json`, add no dependencies, and leave existing `find` and `pick` behaviour unchanged apart from the help expectation now listing `write`.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `python -m safemode write` turns a picked story into a script whose fields are checked against the facts, with every text a viewer sees — logline and buttons included — checked for numbers, and 0–3 free. | 1, 2, 3, 20 | 4 |
| `facts.py` returns `fetched`, `rule`, `story`, `sources` and `sections`, one section per picked item, re-read from the feeds by key; under 90 words it stops and names the missing items. | 4, 5, 6, 7, 8 | 3 |
| `timing.py` computes tokens, beat, speech, line and clock values at 2.6 words a second; `numbers.py` recognizes comma/decimal figures, `k/m/bn/trillion`, currency, number words up to trillions, ordinals first to ninety-ninth, “half a million”, and both written and scaled forms of “4K” and “50m”, while flagging invented numbers. | 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19 | 1, 2 |
| `write.py` checks the four card types (`title`, `stat`, `list`, `versus`) and their optional joke-answer button, rejects card text over the approved letter limits, reports wrong field types as problems instead of crashing, rejects scripts outside 120–185 seconds, with other than 6–9 segments of 1–4 lines in the four moods, or with a `BORROWED` phrase; its prompt carries the approved Norbert, safety, facts and craft rules and makes up to 3 tries, sending problems back. | 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 36 | 3, 4 |
| `episodes/2026-12-22-pilot/` has `facts.json` and a hand-written `script.json` that passes `check` and serves as the prompt’s example; `test_safe_mode_numbers.py` and `test_safe_mode_write.py` pass with no network, secrets or model files, and `ruff check shows` stays clean. | 35, 36, 37, 38 | 3, 4 |
| The existing tests still pass. | 39 | 4 |

## Phase 1: Number reader and invented-number checks
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_numbers.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/safemode/topics.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/__main__.py -->

**Goal:** `numbers.numbers` finds every approved numeric form and `numbers.invented` reports only unknown values above 3.

**Changes:**
- `shows/tech-daily/safemode/numbers.py`: add `import re`.
- Export exactly `def numbers(text: str) -> set[int | float]` and `def invented(text: str, known: set[int | float]) -> list[int | float]`.
- Add internal `_normalise(value: float) -> int | float`; return `int(value)` when `value.is_integer()`, else `float(value)`.
- Add internal `_parse_cardinal(tokens: list[str]) -> int | None` for English number words. It must handle `zero`–`nineteen`, `twenty`–`ninety`, `hundred`, `thousand`, `million`, `billion`, `trillion`, and `and` inside a number phrase. It returns `None` when the token run contains no number word.
- `numbers` must add:
  - comma/decimal figures from regex `(?<![\w.])(-?\d[\d,]*(?:\.\d+)?)(?![\w])`, converting by removing commas and using `_normalise(float(...))`;
  - scaled forms from regex `(?<![\w.])(-?\d[\d,]*(?:\.\d+)?)\s*(k|m|bn|trillion)\b` with `re.IGNORECASE`, adding both the bare figure and the scaled figure using `{"k": 1000, "m": 1_000_000, "bn": 1_000_000_000, "trillion": 1_000_000_000_000}`;
  - number-word values by scanning token runs with regex `[A-Za-z]+(?:-[A-Za-z]+)?`, lowercasing tokens, and passing maximal runs of cardinal/scale words (plus internal `and`) to `_parse_cardinal`;
  - ordinals from a generated map for `first` through `ninetieth` and hyphenated `twenty-first` through `ninety-ninth`, matched with word boundaries and `re.IGNORECASE`;
  - `half a million` via `\bhalf\s+a\s+million\b`, adding `500000`.
- `invented` returns `sorted(value for value in numbers(text) if not (0 <= value <= 3) and value not in known)`, preserving numeric ordering and filtering 0–3.
- `shows/tech-daily/tests/test_safe_mode_numbers.py`: new pytest file with `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`, `from safemode import numbers`, and no network or model access.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_reads_comma_decimal_and_currency`: proves spec 13; assert `numbers.numbers("It costs $1,234.5 and €50.") == {1234.5, 50}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_scales_suffixes`: proves spec 14; assert `numbers.numbers("1.5k 2m 3bn 4trillion") == {1.5, 1500, 2, 2000000, 3, 3000000000, 4, 4000000000000}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_reads_number_words_to_trillions`: proves spec 15; assert `numbers.numbers("two hundred and five") == {205}` and `numbers.numbers("one trillion") == {1000000000000}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_reads_ordinals_first_to_ninety_ninth`: proves spec 16; assert `numbers.numbers("first ninety-ninth") == {1, 99}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_reads_half_a_million`: proves spec 17; assert `numbers.numbers("half a million") == {500000}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_numbers_counts_written_and_scaled_forms`: proves spec 18; assert `numbers.numbers("4K") == {4, 4000}` and `numbers.numbers("50m") == {50, 50000000}`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_invented_keeps_unknown_above_three`: proves spec 19; assert `numbers.invented("42 and 43", {42}) == [43]` and `numbers.invented("0 1 2 3 4", {4}) == []`.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_numbers.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Timing at 2.6 words a second
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/safemode/timing.py, shows/tech-daily/tests/test_safe_mode_numbers.py -->
<!-- frozen: shows/tech-daily/safemode/numbers.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/safemode/topics.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/__main__.py -->

**Goal:** timing functions add token, beat, speech, line and clock values at 2.6 words a second without mutating the input script.

**Changes:**
- `shows/tech-daily/safemode/timing.py`: add `import copy`.
- Export exactly:
  - `def tokens(text: str) -> int`
  - `def beat_seconds(beat: int | float) -> float`
  - `def speech_seconds(tokens: int) -> float`
  - `def line_seconds(line: dict) -> float`
  - `def timeline(script: dict) -> list[dict]`
  - `def apply_timing(script: dict) -> dict`
  - `def clock(seconds: float) -> str`
- Set `WORDS_PER_SECOND = 2.6`.
- `tokens(text)` returns `len(str(text).split())`.
- `beat_seconds(beat)` returns `float(beat)`.
- `speech_seconds(tokens)` returns `round(int(tokens) / WORDS_PER_SECOND, 2)`.
- `line_seconds(line)` returns `round(speech_seconds(tokens(line.get("text", ""))) + beat_seconds(line.get("beat", 0)), 2)`.
- `clock(seconds)` rounds to the nearest whole second, uses `divmod(total, 60)`, and returns `f"{minutes}:{rest:02d}"`.
- `timeline(script)` returns one dict per line in segment order with exact keys `segment`, `line_index`, `text`, `mood`, `direction` when present, `tokens`, `beat`, `speech`, `line`, `clock`. `clock` is the cumulative start time of that line. `line` is the line duration.
- `apply_timing(script)` deep-copies the script, uses `timeline(script)` to add `tokens`, `beat`, `speech`, `line` and `clock` to each line, and adds top-level `total_seconds` and `total_clock`. It must not mutate the input.
- Extend `shows/tech-daily/tests/test_safe_mode_numbers.py` with timing tests; keep the existing number tests unchanged.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_tokens_counts_whitespace_words`: proves spec 9; assert `timing.tokens(" ".join(["word"] * 26)) == 26`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_speech_seconds_at_2_6_words_a_second`: proves spec 10; assert `timing.speech_seconds(26) == 10.0`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_line_seconds_adds_beat`: proves spec 11; assert `timing.line_seconds({"text": " ".join(["word"] * 26), "beat": 2}) == 12.0`.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_timeline_and_apply_timing_add_line_values`: proves spec 12; build a script with two lines, one 26-token line at beat 2 and one 13-token line at beat 0; assert first row `tokens == 26`, `beat == 2.0`, `speech == 10.0`, `line == 12.0`, `clock == "0:00"`, second row `clock == "0:12"`, `line == 5.0`, and `apply_timing` returns `total_seconds == 17.0`, `total_clock == "0:17"` while the input has no `tokens` key.
- [ ] `shows/tech-daily/tests/test_safe_mode_numbers.py`, `test_clock_formats_minutes_and_seconds`: proves `clock`; assert `clock(0) == "0:00"`, `clock(12) == "0:12"`, `clock(65) == "1:05"`.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_numbers.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Facts collection, script check and pilot episode
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/safemode/facts.py, shows/tech-daily/safemode/write.py, shows/tech-daily/episodes/2026-12-22-pilot/facts.json, shows/tech-daily/episodes/2026-12-22-pilot/script.json, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: shows/tech-daily/safemode/numbers.py, shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/safemode/topics.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/safemode/__main__.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py -->

**Goal:** `facts.collect` re-reads picked feeds by key and `write.check` reports every approved script problem without crashing, with a pilot script that passes.

**Changes:**
- `shows/tech-daily/safemode/facts.py`: add `import datetime as dt`. Export `SAFE_RULE = "No party politics, crime, deaths, war, minors; no bodies, family or private life; no swearing."` and `def collect(topic: dict, items: list[dict]) -> dict`.
- `facts.collect` exact return shape:
  - `fetched`: `dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()`;
  - `rule`: `SAFE_RULE`;
  - `story`: section titles plus section lines joined with newlines;
  - `sources`: list of exactly `{"title": str, "url": str}` in `topic["sources"]` order;
  - `sections`: list of exactly `{"title": str, "lines": list[str]}` in `topic["sources"]` order.
- Match `topic["sources"][].key` against `item["key"]`. Use the re-read item’s `title`, `url` and `text` list, never the pick’s stored title. If any key is missing, raise `ValueError("missing picked items: " + ", ".join(missing_keys))`. If `len(story.split()) < 90`, raise `ValueError("not enough text from picked items: " + ", ".join(keys))`.
- `shows/tech-daily/safemode/write.py`: add `import re`, `from . import numbers, timing`.
- Add constants:
  - `MOODS = ("happy", "excited", "shock", "deadpan")`
  - `CARD_TYPES = ("title", "stat", "list", "versus")`
  - `BORROWED = ("bazinga", "have you tried turning it off and on", "that's my spot", "moss", "sheldon", "the it crowd", "it crowd", "the big bang theory", "big bang theory")`
- Export exactly `def check(script: dict, facts: dict) -> tuple[list[str], list[str]]`. The second value lists field paths such as `"logline"`, `"segments[0].lines[1].text"` and `"segments[0].card.button"`.
- `check` must:
  - return `(["script must be an object"], ["script"])` when `script` is not a dict;
  - validate top-level `title` and `logline` strings, `end_card` as 1–3 strings, `segments` as 6–9 dicts;
  - validate each segment’s `name` string, `hook` string at most 40 letters and sentence case (first alphabetic character uppercase), `card` dict, and `lines` list of 1–4 dicts;
  - validate each line’s `text` string, `mood` one of `MOODS`, optional `direction` string, and `beat` as a non-bool int/float >= 0;
  - validate cards using discriminator `"type"`: `title` requires `title` <= 28 and `subtitle` <= 80; `stat` requires `title` <= 28, `big` <= 7, `label` <= 60; `list` requires `title` <= 28, `items` list of 2–4 strings each <= 30; `versus` requires `title` <= 28 and `left`/`right` objects with `name` <= 14 and `value` <= 7;
  - reject any `type` outside `CARD_TYPES`;
  - validate optional `button` on any card as a string <= 14;
  - treat length limits as `len(value)` including spaces and punctuation;
  - collect every viewer-visible text: `title`, `logline`, `end_card` lines, segment `hook`, line `text`, and card strings/buttons; run `numbers.invented(text, known)` over each and add a problem naming the field and invented number;
  - compute `known` only from `facts["story"]`, `facts["sections"]` titles/lines, and `facts["sources"]` titles; do not include `fetched` or `rule`;
  - compute total timing with `timing.timeline(script)` inside `try/except Exception`; if computed and not `120 <= total <= 185`, add a duration problem;
  - check borrowed phrases case-insensitively over every string value in the script using word boundaries for single words, and add a borrowed-phrase problem;
  - never raise for wrong field types; add problems instead.
- Create `shows/tech-daily/episodes/2026-12-22-pilot/facts.json` exactly as:
```json
{
  "fetched": "2026-12-22T00:00:00+00:00",
  "rule": "No party politics, crime, deaths, war, minors; no bodies, family or private life; no swearing.",
  "story": "Norbert works alone in a basement office where the block wall is painted a quiet green and two beige racks hum beside his desk. Three network cables hang above the racks like bunting, one orange, one blue, one pink. Norbert calls the audience users and reads every support document before he touches a machine. Tonight a small update appears on a screen, so he checks the terms, writes a careful note, and asks the chair to remain still. A user calls for help, and Norbert explains that the password must be long, the cable must be labeled, and the chair must stay outside. Later the same user calls back, and he remembers the pink cable and the careful note. He ends with a yes or no question about waiting until morning, then says good night to the users and checks the chair one last time. Someone online is not proof, and the terms are still there if anyone wants them.",
  "sources": [
    {"title": "The basement update", "url": "https://example.com/basement-update"}
  ],
  "sections": [
    {
      "title": "The basement update",
      "lines": [
        "Norbert works alone in a basement office where the block wall is painted a quiet green and two beige racks hum beside his desk.",
        "Three network cables hang above the racks like bunting, one orange, one blue, one pink.",
        "Norbert calls the audience users and reads every support document before he touches a machine.",
        "Tonight a small update appears on a screen, so he checks the terms, writes a careful note, and asks the chair to remain still.",
        "A user calls for help, and Norbert explains that the password must be long, the cable must be labeled, and the chair must stay outside.",
        "Later the same user calls back, and he remembers the pink cable and the careful note.",
        "He ends with a yes or no question about waiting until morning, then says good night to the users and checks the chair one last time.",
        "Someone online is not proof, and the terms are still there if anyone wants them."
      ]
    }
  ]
}
```
- Create `shows/tech-daily/episodes/2026-12-22-pilot/script.json` exactly as:
```json
{
  "title": "Norbert and the Very Small Update",
  "logline": "Norbert reads the terms, guards the cables, and tries to be calm about a tiny update.",
  "end_card": [
    "Norbert will be back after he checks the terms.",
    "Please do not move the chairs.",
    "Good night, users."
  ],
  "segments": [
    {
      "name": "The alert",
      "hook": "Norbert finds a new update.",
      "card": {"type": "title", "title": "A Small Update", "subtitle": "Norbert reads the terms before anyone touches the rack.", "button": "Oh no"},
      "lines": [
        {"text": "Norbert is an anxious man who works in a basement and trusts a checklist more than people.", "mood": "deadpan", "beat": 0.5},
        {"text": "A small update appears on the screen, and he reads the terms before anyone touches the rack.", "mood": "deadpan", "beat": 0.5},
        {"text": "He calls the audience users, because that is the polite word in every support document he keeps.", "mood": "happy", "beat": 0.5}
      ]
    },
    {
      "name": "The chair",
      "hook": "A chair waits by the desk.",
      "card": {"type": "stat", "title": "Chair Watch", "big": "Quiet", "label": "The chair has learned to wait.", "button": "Still"},
      "lines": [
        {"text": "A chair waits beside the desk, and Norbert treats it like a small machine that has learned to be quiet.", "mood": "shock", "beat": 0.5},
        {"text": "He puts a note on the chair that says please remain still, then checks the note twice.", "mood": "deadpan", "beat": 0.5},
        {"text": "The note is not a rule with a number, because Norbert never gives his rules numbers.", "mood": "deadpan", "beat": 0.5}
      ]
    },
    {
      "name": "The cables",
      "hook": "The cables need a salute.",
      "card": {"type": "list", "title": "Cable Rules", "items": ["Orange for people", "Blue for machines", "Pink for questions"], "button": "Ask later"},
      "lines": [
        {"text": "Three cables hang as bunting above the beige racks, orange and blue and pink, and he salutes them.", "mood": "excited", "beat": 0.5},
        {"text": "He says the orange one is for people, the blue one is for machines, and the pink one is for questions.", "mood": "happy", "beat": 0.5},
        {"text": "Nobody asks about the pink cable, which is how Norbert knows the system is running well.", "mood": "deadpan", "beat": 0.5}
      ]
    },
    {
      "name": "The call",
      "hook": "A user calls for help.",
      "card": {"type": "versus", "title": "User vs Norbert", "left": {"name": "User", "value": "Simple"}, "right": {"name": "Norbert", "value": "List"}, "button": "Read terms"},
      "lines": [
        {"text": "A user calls to ask if the update will change anything, and Norbert opens a document with great care.", "mood": "deadpan", "beat": 0.5},
        {"text": "He explains that the password must be long, the cable must be labeled, and the chair must stay outside.", "mood": "deadpan", "beat": 0.5},
        {"text": "The user asks for a simple answer, and Norbert gives a list of small steps instead.", "mood": "happy", "beat": 0.5}
      ]
    },
    {
      "name": "The joke",
      "hook": "Norbert tries a joke.",
      "card": {"type": "title", "title": "Tiny Weather", "subtitle": "A report for computers and their worried humans.", "button": "Oh no"},
      "lines": [
        {"text": "He tries a joke about the update being a tiny weather report for computers, then apologizes to the router.", "mood": "happy", "beat": 0.5},
        {"text": "The joke is mostly on him, because the router does not answer and the chair does not move.", "mood": "deadpan", "beat": 0.5},
        {"text": "He writes the joke in the log anyway, under a heading that says lessons from the basement.", "mood": "deadpan", "beat": 0.5}
      ]
    },
    {
      "name": "The callback",
      "hook": "The same user calls back.",
      "card": {"type": "stat", "title": "Callback", "big": "Again", "label": "The pink cable remembered the question.", "button": "Again"},
      "lines": [
        {"text": "Later the same user calls back, and Norbert remembers the pink cable and the careful note on the chair.", "mood": "happy", "beat": 0.5},
        {"text": "He says the update was small, the checklist held, and the terms were read aloud to the rack.", "mood": "deadpan", "beat": 0.5},
        {"text": "The user laughs, not at the rules, but at the man who saluted a cable and feared a chair.", "mood": "excited", "beat": 0.5}
      ]
    },
    {
      "name": "The sign off",
      "hook": "Norbert says good night.",
      "card": {"type": "list", "title": "Good Night", "items": ["Check the chair", "Thank the user"], "button": "Good night"},
      "lines": [
        {"text": "Norbert ends the show with a yes or no question about whether the update should wait until morning.", "mood": "deadpan", "beat": 0.5},
        {"text": "He reminds everyone that someone online is not proof, and that the terms are still there if anyone wants them.", "mood": "deadpan", "beat": 0.5},
        {"text": "He says good night, users, then checks the chair one last time before the basement lights go out.", "mood": "happy", "beat": 0.5}
      ]
    }
  ]
}
```
- `shows/tech-daily/tests/test_safe_mode_write.py`: new pytest file with `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))`; import `from safemode import facts, write`; add helpers `pilot_script()` and `pilot_facts()` that load the two JSON files from `Path(__file__).resolve().parents[1] / "episodes/2026-12-22-pilot"`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_returns_exact_keys_and_shapes`: proves spec 4 and 5; topic has two sources in order `k1`, `k2`; items include both with different titles; assert set of returned keys is exactly `{"fetched", "rule", "story", "sources", "sections"}`, each source has only `title`/`url`, each section has only `title`/`lines`, and section titles are `["Re-read one", "Re-read two"]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_uses_reread_title_url_and_text`: proves spec 6; stored title is `"Stored"`, re-read title is `"Fresh"`; assert source title, section title, and section lines come from the re-read item.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_reports_missing_key`: proves spec 7; `pytest.raises(ValueError, match="missing picked items: k2")`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_collect_reports_short_story`: proves spec 8; item text has 10 words; `pytest.raises(ValueError, match="not enough text from picked items: k1")`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_pilot_script_passes_check`: proves specs 28–35; assert `write.check(pilot_script(), pilot_facts()) == ([], [])`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_invented_number_in_logline_and_button`: proves spec 20; deep-copy pilot, set `logline = "Norbert counts 43 things."`, set first card `button = "Press 43"`; assert any `"43"` in a problem and names include `"logline"` and `"segments[0].card.button"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_wrong_type_without_raising`: proves spec 21; set `script["logline"] = 42`; assert a problem is returned and no exception escapes.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_duration`: proves spec 22; set every line text to `"short"` and beat to `0`; assert a problem containing `"120-185"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_segment_count`: proves spec 23; keep only five segments; assert a problem containing `"6-9"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_line_count`: proves spec 24; set first segment `lines = []`; assert a line-count problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_bad_mood`: proves spec 25; set first line `mood = "sad"`; assert a mood problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_hook_length_and_case`: proves spec 26; set first hook to `"this hook is too long and not sentence case"`; assert a hook problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_end_card_length`: proves spec 27; set `end_card = []`; assert an end-card problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_title_card_limits`: proves spec 28; set first card `title` to 29 `"x"` and `subtitle` to 81 `"y"`; assert two card problems.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_stat_card_limits`: proves spec 29; set second card `title` to 29 `"x"`, `big` to 8 `"y"`, `label` to 61 `"z"`; assert three card problems.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_list_card_limits`: proves spec 30; set third card `title` to 29 `"x"` and `items = ["y" * 31]`; assert title, count and item problems.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_versus_card_limits`: proves spec 31; set fourth card `title` to 29 `"x"`, `left` to `{"name": "y" * 15, "value": "z" * 8}`, `right` to `{"name": "w" * 15, "value": "v" * 8}`; assert versus card problems.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_button_limit`: proves spec 32; set first card `button = "x" * 15`; assert a button problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_unknown_card_type`: proves spec 33; set first card `type = "quote"`; assert a card-type problem.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_check_reports_borrowed_phrases`: proves spec 34; parametrize over `bazinga`, `have you tried turning it off and on`, `that's my spot`, `Moss`, `Sheldon`, `The IT Crowd`, `The Big Bang Theory`; set first line text to the phrase; assert a borrowed-phrase problem for each.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_write.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Write command, prompt, retries and CLI help
<!-- phase: 4 -->
<!-- targets: shows/tech-daily/safemode/write.py, shows/tech-daily/safemode/__main__.py, shows/tech-daily/tests/test_safe_mode_write.py, shows/tech-daily/tests/test_safe_mode_cli.py -->
<!-- frozen: shows/tech-daily/safemode/numbers.py, shows/tech-daily/safemode/timing.py, shows/tech-daily/safemode/facts.py, shows/tech-daily/safemode/feeds.py, shows/tech-daily/safemode/topics.py, shows/tech-daily/safemode/llm.py, shows/tech-daily/episodes/2026-12-22-pilot/facts.json, shows/tech-daily/episodes/2026-12-22-pilot/script.json, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_topics.py -->

**Goal:** `python -m safemode write` reads a pick file, collects facts, asks the model up to three times with problems sent back, writes `facts.json` and a timed `script.json`, and the CLI help lists `find`, `pick` and `write`.

**Changes:**
- `shows/tech-daily/safemode/write.py`: add `import json`, `import sys`, `from pathlib import Path`, `from . import feeds, llm`.
- Add constants with exact approved text:
  - `NORBERT = "Norbert is an anxious, literal, over-formal basement IT man who corrects everyone and has a house rule for everything. He reads terms and conditions, calls the audience users, and fears chairs, small talk and updates. He is never cruel, and the joke is mostly on him. He is not Moss, Sheldon or any other character or comedian."`
  - `SAFETY = "Safe for advertising: no party politics, crime, deaths, war, or stories about minors; nothing about a person's body, family or private life; no swearing. Every number, name and claim comes from the facts. Hacker News is someone online, never proof. Never open an article page."`
  - `CRAFT = "A plain first line for someone who knows no tech. A laugh every ten seconds. Act-outs. One bit of crowd work. A callback. At most two technical words, each explained by a joke. End with a yes/no question. Norbert never gives his rules numbers."`
- Add `def prompt(facts: dict, topic: dict, example: dict) -> str`. It returns one string containing `NORBERT`, `SAFETY`, `CRAFT`, the facts as pretty JSON, the topic as pretty JSON, the required script shape (top-level `title`, `logline`, `end_card`, 6–9 `segments`; segment `name`, `hook`, `card`, `lines`; line `text`, `mood`, optional `direction`, `beat`; card discriminator `type`), and the pilot `script.json` pretty JSON as the example.
- Add `def build(facts: dict, topic: dict, example: dict, ask=None, tries: int = 3) -> tuple[dict | None, list[str]]`. Resolve `ask = llm.chat_json if ask is None else ask`. Loop exactly `tries` times; on attempts after the first, append `"\n\nPrevious problems:\n- " + "\n- ".join(problems)` to the prompt; call `ask(prompt)`; reject non-dict answers with problem `"the model answer is not a JSON object"`; call `check(answer, facts)`; return `(timing.apply_timing(answer), [])` on no problems; after the loop return `(None, problems)`.
- Add `def write(pick_file: Path, episodes_dir: Path, fetch=None, ask=None) -> int`. Resolve `fetch = feeds.get if fetch is None else fetch` and `ask = llm.chat_json if ask is None else ask`. Read `pick_file` JSON, require string `episode` and dict `topic`. Call `feeds.read(fetch=fetch)` and `facts.collect(topic, items)`; on `ValueError` print `error: {error}` to stderr and return 2. Load the pilot example from `Path(__file__).resolve().parent.parent / "episodes/2026-12-22-pilot/script.json"`. Call `build`. On `None`, print `error: no passing script after 3 tries` and the problems to stderr and return 1 without writing `script.json`. On success, create `episodes_dir / episode` with `mkdir(parents=True, exist_ok=True)`, write `facts.json` and the timed `script.json` with `json.dumps(..., ensure_ascii=False, indent=2) + "\n"`, print the two paths, and return 0.
- `shows/tech-daily/safemode/__main__.py`: import `write` module and add `write = commands.add_parser("write", help="write and check one episode from a pick file")`; add required `--pick-file` as `type=Path`, and `--episodes-dir` as `type=Path, default=Path(__file__).resolve().parent.parent / "episodes"`. Dispatch `find`, then `pick`, then `return write.write(args.pick_file, args.episodes_dir)`.
- `shows/tech-daily/tests/test_safe_mode_cli.py`: update the existing `test_help_lists_exactly_find_and_pick` expected command set from `{"find", "pick"}` to `{"find", "pick", "write"}`; keep the existing `find` and `pick` tests unchanged. Add `test_write_command_calls_write_module` which monkeypatches `safemode.write.write` to return 0 and asserts `safemode.main(["write", "--pick-file", str(tmp_path / "pick.json"), "--episodes-dir", str(tmp_path)]) == 0`.
- Extend `shows/tech-daily/tests/test_safe_mode_write.py` with fake-feed and fake-model tests. Use `monkeypatch.setattr("safemode.feeds.read", lambda fetch=None: items)` to avoid network. Pass `ask=fake_ask` directly to `write.write`; do not rely on monkeypatching default arguments.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_writes_facts_and_checked_script`: proves spec 1; pick file has `episode="2026-12-22-test"` and one topic source key `"k1"`; fake feed item has key `"k1"`, re-read title `"Re-read title"`, URL `"https://example.com/re-read"`, and 100 words of text; fake `ask` returns `pilot_script()`; assert exit 0, both files exist under `tmp_path / "2026-12-22-test"`, `facts.json` has exactly `fetched`, `rule`, `story`, `sources`, `sections`, and `script.json` contains `total_seconds` and per-line `tokens`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_retries_with_first_problem`: proves spec 2; first `ask` returns a deep copy of the pilot with `logline="Norbert counts 43 things."`, second returns the pilot; assert two calls, second prompt contains `"43"`, exit 0, and `script.json` is written.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_write_stops_after_three_failures`: proves spec 3; `ask` always returns the bad 43 script; assert exactly three calls, exit 1, `script.json` does not exist, and stderr contains `"no passing script after 3 tries"` and `"43"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_write.py`, `test_prompt_contains_rules_and_pilot_example`: proves spec 36; call `write.prompt(pilot_facts(), topic, pilot_script())`; assert it contains `"Norbert is an anxious"`, `"Safe for advertising"`, `"Every number, name and claim comes from the facts"`, `"A laugh every ten seconds"`, `"yes/no question"`, and `"Norbert and the Very Small Update"`.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, updated `test_help_lists_exactly_find_and_pick`: proves spec 39; assert help command names are exactly `{"find", "pick", "write"}` and the existing `find`/`pick` behaviour tests remain unchanged and pass.
- [ ] `shows/tech-daily/tests/test_safe_mode_cli.py`, `test_write_command_calls_write_module`: proves the new CLI dispatches to `write.write` without network or model.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Number-word parsing can over-match ordinary words such as `someone` or `mostly`; Phase 1 uses token runs and word-boundary regexes, and its tests cover phrases rather than substrings.
- Scaled suffixes can double-count or miss `4K`/`50m`; Phase 1 tests assert both bare and scaled values.
- Timing rounding can move a borderline script outside 120–185 seconds; Phase 2 tests fix exact rounding and Phase 3’s pilot test proves the full script total.
- `check` can crash on wrong JSON shapes; Phase 3’s wrong-type test and defensive `try/except` around timing catch this.
- Card limits depend on using `len(value)` including spaces; Phase 3’s per-card limit tests lock that interpretation.
- Borrowed-phrase matching can false-positive on substrings; Phase 3 uses case-insensitive word-boundary matching for single words and tests `mostly` indirectly through the passing pilot.
- The write command can accidentally use a network/model default in tests; Phase 4 passes fake `ask` and monkeypatches `feeds.read`, and the retry tests count calls.
- The existing help test will fail until its expected set includes `write`; Phase 4 explicitly updates that test while keeping `find` and `pick` behaviour tests unchanged.

## Open questions
- The approved design does not define `facts.collect`’s `fetched` and `rule`; this plan assumes `fetched` is an ISO-8601 UTC timestamp of collection and `rule` is the exact `SAFE_RULE` advertising-safety statement above.
- The `write` command arguments and output paths are not named; this plan assumes `--pick-file` and `--episodes-dir`, with output under `<episodes-dir>/<episode>/facts.json` and `script.json`.
- The 90-word stop is not specified per item or whole story; this plan assumes the collected `story` text as a whole, matching the 90-word threshold used when stories are suggested.
- The missing-item and short-story reporting mechanism is not specified; this plan assumes `facts.collect` raises `ValueError` naming the keys, matching the existing CLI’s `ValueError` handling.
- The second return value of `check` is named `names` but its contents are not defined; this plan assumes it lists field paths that produced problems.
- The script card discriminator is not shown in the approved design; this plan fixes it as the string field `"type"` with values `title`, `stat`, `list` and `versus`.
- The timing signatures and shapes are not given; this plan fixes them as `tokens(text) -> int`, `beat_seconds(beat) -> float`, `speech_seconds(tokens) -> float`, `line_seconds(line) -> float`, `timeline(script) -> list[dict]`, `apply_timing(script) -> dict`, and `clock(seconds) -> "M:SS"`, with `timeline` rows carrying `segment`, `line_index`, `text`, `mood`, optional `direction`, `tokens`, `beat`, `speech`, `line` and `clock`.
- “Letters” in card limits is assumed to mean `len(value)`, including spaces and punctuation.
- The prompt builder is not named; this plan exposes it as `write.prompt(facts, topic, example) -> str`.
- “Either series’ name” is not written out; this plan assumes `The IT Crowd` and `The Big Bang Theory` are included in `BORROWED`.
- Adding `write` changes `safemode --help`; this plan assumes the existing help test’s expected set is updated to `{find, pick, write}` while `find` and `pick` behaviour stays unchanged.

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

