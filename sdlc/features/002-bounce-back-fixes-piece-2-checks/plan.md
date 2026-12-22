<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/bounce-back-fixes.md#rules-for-every-piece,docs/bounce-back-fixes.md#facts-the-plan-must-not-guess,docs/bounce-back-fixes.md#done,docs/bounce-back-fixes.md#piece-2@89bb052 -->
## Approach
Extend `write.numbers` in place so it reads English word amounts and suffixes while preserving today’s digit and Chinese results; add `known_numbers(facts)` and use it only for the number side of `check`; move the sound vocabulary to `book.BEAT_WORDS` and validate lowered beats; strip `say` from generated lines and prompt examples while keeping `voice.py`’s hand-written `say` path. All work stays in the show’s tools and its single pytest file, with no new dependency and no episode changes.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `write.numbers(text)` reads whole amounts in figures and words — `Two million fans`, `2.5 million`, `£50m`, `a hundred goals`, `two hundred thousand`, `3亿`, `三亿五千万`, `2.3 goals` — returns a whole value as an `int`, finds no number in `hundreds of fans`, and every case in today's number tests keeps its result. | 1, 2, 3, 4 | Phase 1 |
| New `write.known_numbers(facts)` holds the numbers of the section titles and lines and of each game's league, date, status, names, scores, records, leaders, recap title and recap, never the game ids, `fetched`, `from`, `to`, `source`, `rule` or `story` (a facts file holding only `fetched` `08:47Z` and a game id yields neither 47 nor the id), it also holds 50 for a `50m` in the facts, and `check` uses it in place of `numbers(source)` while the names check keeps its source. | 5, 6, 7, 8, 9 | Phase 2 |
| `clean` puts `beat` in lower case, and `check` reports "segment N line N beat must be one of ..." for a beat containing none of the sound words the show knows (`观众大笑` is a problem, `Big laugh` passes as `big laugh`). | 11, 12, 13, 14 | Phase 3 |
| Both prompts tell the model not to exaggerate with numbers ("a million times", "a hundred percent"); `clean` removes `say` from every line and the prompt no longer shows it in the example, while `voice.py` still reads a `say` in a script written by hand. | 15, 16, 17, 18 | Phase 4 |
| A table of cases covers `numbers`, and the Man United set treats "Two million fans cried." as a problem. | 10, 19 | Phase 1 for the table; Phase 2 for the Man United check |
| The existing tests still pass. | 19 | Phases 1–4 |

## Phase 1: Number reader
<!-- phase: 1 -->
<!-- targets: shows/sports-daily/tools/write.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/book.py, shows/sports-daily/tools/voice.py, shows/sports-daily/tools/sfx.py, shows/sports-daily/requirements.txt -->

**Goal:** `write.numbers` returns the new whole-amount values, keeps every old result, and leaves `hundreds of fans` empty.

**Changes:**
- `shows/sports-daily/tools/write.py`: change the signature to `def numbers(text: str) -> set[int | float]:`.
- Add module constants before `numbers`:
  - `_ENGLISH_SMALL = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}`
  - `_ENGLISH_SCALES = {"hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000}`
  - `_SUFFIXES = {"k": 1000, "m": 1000000, "mn": 1000000, "bn": 1000000000}`
  - `_CHINESE_UNITS = {"亿": 100000000, "万": 10000, "千": 1000}`
- Add `def _whole(value: float) -> int | float: return int(value) if value.is_integer() else value`.
- Add `def _english_number(words: str) -> int | None:` using these exact rules: lower-case and split on spaces/hyphens; skip `and`; `a`/`an` adds `1` only once at the start; `_ENGLISH_SMALL` adds to `current`; `hundred` sets `current = max(current, 1) * 100`; `thousand`, `million`, `billion` add `max(current, 1) * scale` to `total` and reset `current`; return `total + current` if any number word was seen, else `None`.
- Replace the body of `numbers` with this sequence:
  1. `found: set[int | float] = set()` and `masked = list(text)`.
  2. Iterate `re.finditer(r"(?<![A-Za-z0-9.])(\d[\d,]*(?:\.\d+)?)\s*(k|mn|m|bn|million|billion|thousand|hundred|亿|万|千)?", text, re.I)`. For each match, `base = float(match.group(1).replace(",", ""))`; `suffix = (match.group(2) or "").lower()`; multiply by `_SUFFIXES`, `_ENGLISH_SCALES` or `_CHINESE_UNITS` when present, otherwise use `base`; add `_whole(value)`; blank the matched span in `masked` with spaces.
  3. Run `re.finditer(r"\b(?:(?:a|an)\s+)?(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion)(?:[\s-]+(?:and[\s-]+)?(?:a|an|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion))*\b", "".join(masked), re.I)`; for each match call `_english_number`, and if not `None` add `_whole(float(value))`.
  4. Run `re.finditer(r"[零〇一二三四五六七八九十百千万亿两]*[零〇一二三四五六七八九两十][零〇一二三四五六七八九十百千万亿两]*", text)`; for each run add `chinese_number(run)`.
  5. Return `found`.
- `shows/sports-daily/tests/test_flow.py`: append rows to the existing `test_numbers` parameter table without changing old rows:
  - `("Two million fans", {2000000})`
  - `("2.5 million", {2500000})`
  - `("£50m", {50000000})`
  - `("50m", {50000000})`
  - `("a hundred goals", {100})`
  - `("two hundred thousand", {200000})`
  - `("3亿", {300000000})`
  - `("三亿五千万", {350000000})`
  - `("2.3 goals", {2.3})`
  - `("hundreds of fans", set())`
- Add `test_whole_amounts_are_ints` in the same file: parameterize over `"Two million fans"`, `"2.5 million"`, `"£50m"`, `"50m"`, `"a hundred goals"`, `"two hundred thousand"`, `"3亿"`, `"三亿五千万"`; assert every returned value is an `int`. Add one assertion that `write.numbers("2.3 goals") == {2.3}` and its member is a `float`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, existing test `test_numbers`: appended rows prove spec behaviours 1–4; no existing row is weakened. No teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, new test `test_whole_amounts_are_ints`: proves whole values are `int` and `2.3` stays `float`; no fixtures.
- [ ] `python -m pytest shows/sports-daily/tests/test_flow.py -v` exits 0, including the untouched `test_chinese_numbers`.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Known facts numbers
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/tools/write.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/book.py, shows/sports-daily/tools/voice.py, shows/sports-daily/tools/sfx.py, shows/sports-daily/requirements.txt -->

**Goal:** `write.known_numbers(facts)` returns only numbers a reader can see in the selected facts fields, and `check` uses it for the number check while names still come from the full source.

**Changes:**
- `shows/sports-daily/tools/write.py`: add `def _fact_strings(value: object) -> list[str]:` returning `[value]` for `str`, recursively collecting values (not mapping keys) for `dict` and `list`, and `[]` otherwise.
- Add `def known_numbers(facts: dict) -> set[int | float]:` exactly:
  - `values: list[str] = []`.
  - For each `section` in `facts.get("sections") or []` when it is a `dict`, extend `values` with `_fact_strings(section.get("title"))` and `_fact_strings(section.get("lines"))`.
  - For each `game` in `facts.get("games") or []` when it is a `dict`, extend `values` with `_fact_strings(game.get(key))` for `"league"`, `"date"`, `"status"`, `"recap_title"`, `"recap"`.
  - For `side_key` in `("home", "away")` with `side = game.get(side_key)` if `isinstance(side, dict)`, extend `values` with `_fact_strings(side.get(key))` for `"name"`, `"short"`, `"record"`, `"leaders"`; for `"score"`, append `str(score)` when it is `int` or `float`, else extend with `_fact_strings(score)`.
  - Do not read `id`, `fetched`, `from`, `to`, `source`, `rule` or `story`.
  - Build `known: set[int | float] = set()`; for each string in `values`, `known |= numbers(value)`.
  - For each `re.finditer(r"(?<![A-Za-z0-9.])(\d[\d,]*(?:\.\d+)?)\s*(m|mn)\b", value, re.I)`, add the bare base value: `int(base)` if `base.is_integer()` else `base`.
  - Return `known`.
- In `check`, keep `source` exactly as it is for the names/language path; replace only the line that currently builds the allowed numbers from the full source (`known = numbers(source)`) with `known = known_numbers(facts)`.
- `shows/sports-daily/tests/test_flow.py`: add `test_known_numbers_reads_the_facts_the_reader_sees` with facts whose section title, section lines, game `league`, `date`, `status`, home/away `name`, `short`, `score`, `record`, nested `leaders`, `recap_title` and `recap` all contain `"2"`; assert `2 in write.known_numbers(facts)` and `write.known_numbers({}) == set()`.
- Add `test_known_numbers_ignores_metadata_and_game_ids`: facts `{"fetched": "08:47Z", "from": "147", "to": "247", "source": "347", "rule": "447", "story": "547", "games": [{"id": "647"}]}`; assert `47 not in write.known_numbers(facts)` and none of `{147, 247, 347, 447, 547, 647}` are in the result.
- Add parameterized `test_known_numbers_adds_the_bare_metre_figure`:
  - `("50m", {50000000, 50}, set())`
  - `("50mn", {50000000, 50}, set())`
  - `("50k", {50000}, {50})`
  - `("50bn", {50000000000}, {50})`
  Use `facts = {"sections": [{"title": "", "lines": [line]}]}`; assert expected values are present and absent values are not.
- Add `test_a_number_in_the_fetched_time_is_still_invented`: take `facts, script = facts_and_script()`, replace `facts` with `{"fetched": "08:47Z", "games": [{"id": "647"}]}`, set `script["segments"][0]["lines"][0]["text"] = "47"`, call `write.check(script, facts)`, assert some problem contains `"47"`.
- Add `test_the_man_united_set_catches_two_million_fans`: take `facts, script = facts_and_script()`, append `" Two million fans cried."` to `script["segments"][0]["lines"][0]["text"]`, call `write.check(script, facts)`, assert some problem contains `"2000000"`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_known_numbers_reads_the_facts_the_reader_sees`: proves spec behaviours 5 and 7; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_known_numbers_ignores_metadata_and_game_ids`: proves spec behaviour 6; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_known_numbers_adds_the_bare_metre_figure`: proves spec behaviour 8; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_a_number_in_the_fetched_time_is_still_invented` and `test_the_man_united_set_catches_two_million_fans`: prove spec behaviours 9 and 10; no teardown.
- [ ] `python -m pytest shows/sports-daily/tests/test_flow.py -v` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Beat vocabulary and validation
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/tools/book.py, shows/sports-daily/tools/write.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/sports-daily/tools/voice.py, shows/sports-daily/tools/sfx.py, shows/sports-daily/requirements.txt -->

**Goal:** `book.BEAT_WORDS` holds the known sound words, `clean` lower-cases beats, and `check` reports unknown or empty beats with the required prefix.

**Changes:**
- `shows/sports-daily/tools/book.py`: add exactly `BEAT_WORDS: tuple[str, ...] = ("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")` near the module constants. Do not add `import sfx`.
- `shows/sports-daily/tools/write.py`: add `import book` at the top if it is not already imported.
- In `clean`, for every returned line dict set `line["beat"] = _text(line.get("beat", "")).lower()` before the line is returned; keep all other line fields unchanged.
- In `check`, after the existing number problems are appended, add beat validation over 1-based segment and line indexes:
  - `beat = _text(line.get("beat", "")).lower()`
  - `if not any(word in beat for word in book.BEAT_WORDS):`
  - append exactly `f"segment {si} line {li} beat must be one of {', '.join(book.BEAT_WORDS)}"`
  This must report for `""` and for `"观众大笑"`, and must not report for `"Big laugh"` or `"big laugh"`.
  If `check` already has a beat check, replace that check with this loop rather than adding a duplicate.
- `shows/sports-daily/tests/test_flow.py`: add `test_book_beat_words_are_the_known_sounds`: `import book`, assert the tuple equals `("rimshot", "air horn", "trombone", "groan", "gasp", "shout", "cheer", "applause", "roar", "laugh")`, and assert `"import sfx"` is not in `Path(book.__file__).read_text(encoding="utf-8")`.
- Add `test_clean_lowercases_a_beat`: take `facts, script = facts_and_script()`, set `script["segments"][0]["lines"][0]["beat"] = "Big Laugh"`, call `write.clean(script)`, assert the returned first line’s `beat` is `"big laugh"`.
- Add `test_a_big_laugh_passes_and_an_unknown_or_empty_beat_is_a_problem`:
  - Fresh `facts, script = facts_and_script()`, set first beat `"Big laugh"`, call `write.check(script, facts)`, assert no problem starts with `"segment 1 line 1 beat must be one of "`.
  - For each bad beat in `("观众大笑", "")`, fresh `facts, script = facts_and_script()`, set first beat, call `write.check(script, facts)`, assert a problem starts with `"segment 1 line 1 beat must be one of "` and contains `"laugh"`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_book_beat_words_are_the_known_sounds`: proves spec behaviour 11; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_clean_lowercases_a_beat`: proves spec behaviour 12; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_a_big_laugh_passes_and_an_unknown_or_empty_beat_is_a_problem`: proves spec behaviours 13 and 14; no teardown.
- [ ] `python -m pytest shows/sports-daily/tests/test_flow.py -v` exits 0, including the existing facts-and-script check.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 4: Remove generated `say`, warn on exaggeration, keep hand-written `say`
<!-- phase: 4 -->
<!-- targets: shows/sports-daily/tools/write.py, shows/sports-daily/tools/voice.py, shows/sports-daily/tests/test_flow.py, shows/sports-daily/README.md -->
<!-- frozen: shows/sports-daily/tools/book.py, shows/sports-daily/tools/sfx.py, shows/sports-daily/requirements.txt, shows/sports-daily/requirements.in -->

**Goal:** Generated lines and prompt examples no longer use `say`, both prompts warn against numeric exaggeration, and a hand-written line’s `say` is still the text chosen for speech.

**Changes:**
- `shows/sports-daily/tools/write.py`: in `clean`, after lowering `beat`, call `line.pop("say", None)` on every returned line dict. Do not remove `"text"`, captions, or any other field.
- In `prompt`, remove every `"say"` entry from the script JSON example in both `lang == "en"` and `lang == "zh"` branches. Add these exact literal instruction sentences:
  - English branch: `Never exaggerate with numbers: no "a million times", no "a hundred percent".`
  - Chinese branch: `不要用数字夸张，例如 "a million times"、"a hundred percent"。`
  Ensure neither returned prompt contains the substring `'"say"'`.
- `shows/sports-daily/tools/voice.py`: add private `def _speech_text(line: dict) -> str:` with one-line docstring `"""Return the words to speak; a hand-written script may set say."""` and body `return line.get("say") or line.get("text", "")`. Replace the existing expression in `main` that chooses speech text with `_speech_text(line)`. Keep every public signature and the line’s `text` field untouched.
- `shows/sports-daily/README.md`: if it documents a generated script line or the prompt example, remove `say` from that example and add one sentence that `voice.py` still honours `say` in a hand-written script. If it does not describe either, make no textual change.
- `shows/sports-daily/tests/test_flow.py`: add `test_clean_removes_say_from_every_line`: take `facts, script = facts_and_script()`, set `script["segments"][0]["lines"][0]["say"] = "spoken"` and `script["segments"][0]["lines"][-1]["say"] = "spoken"`, call `write.clean(script)`, assert `"say" not in line` for every line in every segment.
- Add `test_prompts_hide_say_and_warn_about_number_exaggeration`: take `facts, _ = facts_and_script()`, use `topic = {"title": "Topic", "key": "sport/league:1", "angle": "angle"}`, and for `lang` in `("en", "zh")` call `write.prompt(facts, topic, lang)`; assert `'"say"' not in text`, `"a million times" in text`, and `"a hundred percent" in text`.
- Add `test_a_hand_written_say_is_read_by_voice`: `import voice`, set `line = {"text": "caption", "say": "spoken"}`, assert `voice._speech_text(line) == "spoken"`, and assert `line["text"] == "caption"`.

**Definition of done:**
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_clean_removes_say_from_every_line`: proves spec behaviour 15; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_prompts_hide_say_and_warn_about_number_exaggeration`: proves spec behaviours 16 and 17; no teardown.
- [ ] `shows/sports-daily/tests/test_flow.py`, `test_a_hand_written_say_is_read_by_voice`: proves spec behaviour 18 without starting a model or server; no teardown.
- [ ] `python -m pytest shows/sports-daily/tests/test_flow.py -v` exits 0.

**Verify:**
```bash
python -m pytest shows/sports-daily/tests/test_flow.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Phase 1’s new number scanner could change an old number result; the untouched `test_numbers` and `test_chinese_numbers` rows plus the full file catch it.
- Phase 2’s `known_numbers` could miss a selected field or accidentally include metadata/game ids; the metadata and selected-field tests catch the first two, and the `fetched`-only check test catches the number-check wiring.
- Phase 3’s beat validation could reject a valid existing beat or miss an empty beat; `test_book_beat_words_are_the_known_sounds`, the `Big laugh` pass case, the `观众大笑`/empty cases, and the existing facts-and-script check catch it.
- Phase 4 could remove `say` from the generated script but break the hand-written path; `test_clean_removes_say_from_every_line` and `test_a_hand_written_say_is_read_by_voice` catch that.
- Phase 4’s prompt test could use a topic shape the prompt does not accept; the test fails at the review gate and the topic literal can be adjusted without changing production behaviour.
- Phase 4’s README edit is not test-covered; the reviewer checks that only the documented `say` example and one hand-written note changed.

## Open questions
- `voice.py`’s exact synthesis call site is not shown in the facts. Assumption: the existing speech-text expression is `line.get("say") or line["text"]`; Phase 4 extracts it into private `_speech_text` and calls that from `main`, without changing public signatures. If the call site differs, use the existing speech-text expression and keep the same private helper.
- The prompt test assumes `write.prompt(facts, {"title": "Topic", "key": "sport/league:1", "angle": "angle"}, lang)` is accepted; the prompt function already takes a topic dict and the test supplies extra harmless keys.
- `leaders` shape is not shown. Assumption: `known_numbers` collects string values recursively under `leaders`, ignores mapping keys, and separately includes a numeric `score` when present.
- `BEAT_WORDS` type and order are taken from the spec’s Interfaces section as a tuple in the stated order.
- `shows/sports-daily/README.md` may not mention `say`; Phase 4 only edits the relevant example or sentence if present.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/002-bounce-back-fixes-piece-2-checks/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/002-bounce-back-fixes-piece-2-checks`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

