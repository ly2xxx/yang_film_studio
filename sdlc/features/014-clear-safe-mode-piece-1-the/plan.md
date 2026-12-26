<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#piece-1@cfd6967 -->
## Approach
Add a small, pure `logline` parser and three corrective `problems` messages, update the prompt, README, and pilot logline, then draw a story band at `STORY_BAND` from the existing stage colours and `look.fit_lines`, leaving the Safe Mode plate as the fallback for every rejected or missing logline.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `banner` accepts only `<source>: <sentence>`, where the source is one of Ars Technica, TechCrunch or Hacker News and the sentence is 1–120 letters; a missing source, an unknown source, and a 121-letter sentence produce no banner, with tests for each case. | 1, 2, 3, 4 | Phase 1 |
| `checks.problems` gives one corrective sentence for each new refusal: a logline not starting with an allowed source from the facts plus a colon and space, a sentence over 120 letters with its length, and any logline containing the word “Norbert”. | 5, 6, 7 | Phase 1 |
| During playback, the story band appears at the top after the hook in every segment, with a cream strip, an amber block containing “The story” and the source, and the sentence in ink; an old long/Norbert logline or no logline still shows the Safe Mode plate, and the hook band and end card are unchanged. | 8, 9, 10, 12, 13 | Phase 2 |
| A 120-letter sentence of “W”s and an ordinary 120-letter sentence stay inside the strip and off the amber block. | 11 | Phase 2 |
| The pilot script in both copies changes only its logline to `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.` and shows the banner; the prompt rule and README describe the banner as the logline; `ruff check shows` is clean; no other committed episode changes. | 14, 15, 16, 17, 18, 19 | Phase 1, Phase 2 |
| The existing tests still pass. | 20 | Phase 1, Phase 2 |

## Phase 1: Logline checks, prompt, pilot
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/episodes/2026-12-22-pilot/script.json, docs/safe-mode/pilot/script.json, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/conftest.py, shows/tech-daily/stage.py, shows/tech-daily/sources.py, shows/tech-daily/look.py, shows/tech-daily/show.toml, shows/tech-daily/install.sh -->

**Goal:** A valid `logline` produces `(source, sentence)`, invalid loglines produce no banner plus one corrective `problems` sentence per new refusal, and the prompt, README, and both pilot copies describe and use the approved pilot logline.

**Changes:**
- `shows/tech-daily/checks.py`: add `BANNER = 120` and `SOURCES = ("Ars Technica", "TechCrunch", "Hacker News")` next to the existing constants. Add:
  - `def _allowed_sources(facts: dict) -> list[str]` returning the ordered, de-duplicated source names from `section["title"].split(": ", 1)[0]` for each `facts["sections"]` entry whose title contains `": "`.
  - `def banner(logline: str) -> tuple[str, str] | None`: loop `for source in SOURCES:`, set `prefix = f"{source}: "`, and if `logline.startswith(prefix)` then set `sentence = logline[len(prefix):]`; return `(source, sentence)` only when `1 <= len(sentence) <= BANNER`, otherwise return `None`. After the loop return `None`. Length is `len(sentence)` characters, including spaces and punctuation.
  - In `problems(script, facts, language) -> list[str]`, after the existing `found` and `everything` assignments and before the final `return found + [BORROWED...]`, read `logline = script["logline"]` and append exactly these messages:
    - `f"logline must start with one of the sources in the facts, then a colon and a space: {', '.join(_allowed_sources(facts))}"` when `not any(logline.startswith(f"{name}: ") for name in _allowed_sources(facts))`.
    - Else take `sentence = logline.split(": ", 1)[1]`; if `len(sentence) > BANNER`, append `f"logline sentence is too long: {len(sentence)} letters, but the banner allows at most {BANNER}"`.
    - If `re.search(r"\bNorbert\b", logline)` is truthy, append exactly `"logline must be only the news and must not contain Norbert"`.
- `shows/tech-daily/prompts.py`: append this paragraph to `RULES` without removing existing text: `THE LOGLINE IS THE ON-SCREEN STORY BANNER: start it with the source's name exactly as the facts section title has it, then a colon and a space, then one plain sentence of at most 120 letters. Say who did what, with the company's or product's name and the number that matters; no joke, no Norbert, and understandable without the article or its headline.`
- `shows/tech-daily/README.md`: add one sentence: `The script's \`logline\` is the on-screen story banner: the source, a colon, and one plain sentence of at most 120 letters.`
- `shows/tech-daily/episodes/2026-12-22-pilot/script.json` and `docs/safe-mode/pilot/script.json`: replace only the existing `logline` string value with `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.` Preserve every other byte and keep the two files byte-identical.
- `shows/tech-daily/tests/test_safe_mode_script.py`: change `valid_script()`'s `logline` to `Ars Technica: Strava now costs $80 a year.` so the existing otherwise-valid tests pass the new source rule. Add the tests listed below. If `test_the_pilot_is_the_approved_one_and_passes` hard-codes the old pilot logline, update that expectation to the new exact pilot logline; keep its byte comparison and `scripts.check` assertions.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_accepts_120_letters_for_every_source`: proves behaviours 1 and 4. Loop over `checks.SOURCES` and assert `checks.banner(f"{source}: {'W' * 120}") == (source, "W" * 120)`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_missing_source`: proves behaviour 2. Assert `checks.banner("W" * 120) is None` and `checks.banner("A short set.") is None`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_unknown_source`: proves behaviour 2. Assert `checks.banner("The Verge: A short set.") is None`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_121_letters`: proves behaviour 3. Assert `checks.banner(f"Ars Technica: {'W' * 121}") is None`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_empty_sentence`: proves behaviour 3. Assert `checks.banner("Ars Technica: ") is None`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_sources_match_feeds`: proves behaviour 4. Assert `checks.SOURCES == tuple(feed[0] for feed in sources.FEEDS[:3])` using the existing `sources` import in the file; do not modify `sources.py`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_names_allowed_sources_for_a_missing_source`: proves behaviour 5. Take `script = valid_script()`, set `script["logline"] = "A short set."`, and assert `checks.problems(script, valid_facts(), "en") == ["logline must start with one of the sources in the facts, then a colon and a space: Ars Technica"]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_names_allowed_sources_for_an_unknown_source`: proves behaviour 5. Set `script["logline"] = "The Verge: A short set."` and assert the same one-message list.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_reports_a_121_letter_sentence_with_its_length`: proves behaviour 6. Set `script["logline"] = "Ars Technica: " + "W" * 121` and assert `checks.problems(script, valid_facts(), "en") == ["logline sentence is too long: 121 letters, but the banner allows at most 120"]`.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_rejects_norbert_in_the_logline`: proves behaviour 7. Set `script["logline"] = "Ars Technica: Norbert tries the Strava recap."` and assert `checks.problems(script, valid_facts(), "en") == ["logline must be only the news and must not contain Norbert"]`.
- [ ] Existing `test_the_pilot_is_the_approved_one_and_passes` proves behaviours 14 and 16 for the pilot pair and `scripts.check`; it must pass with the new logline, byte-identical pilot copies, and no `problems`.
- [ ] Any other observable check: `ruff check shows` exits 0.
- [ ] Any other observable check: the inline git check in Verify proves only the two named pilot `script.json` files changed under `shows/tech-daily/episodes` and `docs/safe-mode/pilot`, and that only their `logline` key differs from the approved tag.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_script.py -v
ruff check shows
python - <<'PY'
import json
import subprocess
from pathlib import Path

base = "sdlc/014-clear-safe-mode-piece-1-the/approved"
changed = subprocess.check_output(
    ["git", "diff", "--name-only", base, "--", "shows/tech-daily/episodes", "docs/safe-mode/pilot"],
    text=True,
).splitlines()
allowed = {
    "shows/tech-daily/episodes/2026-12-22-pilot/script.json",
    "docs/safe-mode/pilot/script.json",
}
assert set(changed) <= allowed, changed
for path in sorted(allowed):
    old = json.loads(subprocess.check_output(["git", "show", f"{base}:{path}"], text=True))
    new = json.loads(Path(path).read_text(encoding="utf-8"))
    old_without = {key: value for key, value in old.items() if key != "logline"}
    new_without = {key: value for key, value in new.items() if key != "logline"}
    assert old_without == new_without, path
PY
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Story band on the stage
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/stage.py, shows/tech-daily/tests/test_safe_mode_stage.py -->
<!-- frozen: shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/episodes/2026-12-22-pilot/script.json, docs/safe-mode/pilot/script.json, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/conftest.py, shows/tech-daily/sources.py, shows/tech-daily/look.py -->

**Goal:** `Show.frame` draws the approved story band after the hook whenever `checks.banner` accepts the script’s logline, and otherwise keeps drawing the existing Safe Mode plate, with the 120-character layout staying inside the cream strip and off the amber block.

**Changes:**
- `shows/tech-daily/stage.py`: add `from . import checks` beside the existing `from . import look` import if it is not already present. Add `STORY_BAND = (170, 14, 1110, 96)`.
- Add `def story_band(img: Image.Image, source: str, sentence: str) -> None:` using `d = ImageDraw.Draw(img)` and `left, top, right, bottom = STORY_BAND`. Draw, in this order:
  - `d.rounded_rectangle(STORY_BAND, radius=8, fill=CREAM, outline=INK, width=4)`
  - `d.rounded_rectangle((left, top, left + 150, bottom), radius=8, fill=AMBER)`
  - `d.rounded_rectangle(STORY_BAND, radius=8, outline=INK, width=4)`
  - `d.text((left + 75, top + 28), "The story", font=look.font(22, bold=True), fill=INK, anchor="mm")`
  - `d.text((left + 75, top + 57), source, font=look.font(16, bold=False), fill=INK, anchor="mm")`
  - `text_left = left + 150 + 20`, `text_right = right - 20`, `text_width = text_right - text_left`, `text_top = top + (bottom - top - 70) // 2`.
  - `font, lines, step = look.fit_lines(d, sentence, text_width, 70, 25, least=14, bold=True)`.
  - `y = text_top + (70 - step * len(lines)) // 2`; for each `line` in `lines`, call `d.text((text_left, y), line, font=font, fill=INK)` and then `y += step`.
- `Show.__init__`: after the existing script assignment, store `self.banner = checks.banner(script["logline"]) if "logline" in script else None`.
- `Show.frame`: replace the existing `elif t > LEAD: _plate(img)` body with `elif t > LEAD:` followed by `story_band(img, *self.banner) if self.banner else _plate(img)`. Do not change hook-band timing, end-card timing, or any other branch.
- `shows/tech-daily/tests/test_safe_mode_stage.py`: add the tests listed below. Use the file’s existing `small()`, `drawn()`, and `monkeypatch` patterns; every monkeypatch is automatically undone by pytest.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_story_band_draws_cream_strip_amber_block_and_text`: proves behaviour 9. Build `img = drawn(stage.story_band, "Ars Technica", "Strava asks $80.")`; assert `img.getpixel((stage.STORY_BAND[0] + 10, stage.STORY_BAND[1] + 40)) == stage.AMBER` and `img.getpixel((stage.STORY_BAND[0] + 300, stage.STORY_BAND[1] + 10)) == stage.CREAM`. Monkeypatch `stage.ImageDraw.ImageDraw.text` to append `(xy, text, kwargs.get("font"), kwargs.get("fill"))` while calling the real method; assert there is a call with text `"The story"`, fill `stage.INK`, and font size 22; a call with `"Ars Technica"`, fill `stage.INK`, font size 16, and a larger `y` than `"The story"`; and at least one sentence call with fill `stage.INK`, font size `<= 25`, and `x == stage.STORY_BAND[0] + 150 + 20`. Monkeypatch `stage.look.font` to record `(size, bold)` while returning the real font; assert `(22, True)` and `(16, False)` are recorded and some recorded `(size, True)` has `size <= 25`.
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_frame_draws_story_band_after_hook_in_every_segment`: proves behaviour 8. Use `script = small("happy", "sad")`; set `script["logline"] = "Ars Technica: Strava now costs $80 a year."`; monkeypatch `stage.story_band` to append `(source, sentence)` and `stage._plate` to append `"plate"`; call `images = stage.Show(script).stills()`; assert `len(images) == len(script["segments"])`, `len(bands) == len(script["segments"])`, each band equals `("Ars Technica", "Strava now costs $80 a year.")`, and `plates == []`.
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_old_or_missing_logline_draws_the_plate`: proves behaviour 10. Parametrize over `"A long old logline that names Norbert and has no source."` and `None`; for `None`, `script = small("happy")` and `script.pop("logline")`; otherwise set `script["logline"] = value`. Monkeypatch `stage.story_band` and `stage._plate` to record calls; call `stage.Show(script).frame(stage.LEAD + 1)`; assert exactly one `_plate` call and no `story_band` call.
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_120_letter_sentences_stay_inside_the_story_strip`: proves behaviour 11. Parametrize over `"W" * 120` and `ordinary = ("Strava users in Mumbai can share their yearly recap without paying the eighty dollar fee. " * 2)[:120]` while asserting `len(ordinary) == 120`. Monkeypatch `stage.look.fit_lines` to call the real function, record `(width, height, start, least, bold, font, lines, step)`, and return it. Call `drawn(stage.story_band, "Ars Technica", sentence)`. Assert `height == 70`, `start == 25`, `least == 14`, `bold is True`, every line satisfies `stage.STORY_BAND[0] + 150 + 20 + font.getlength(line) <= stage.STORY_BAND[2] - 20`, and `step * len(lines) <= 70`.
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_pilot_draws_the_story_band_after_the_hook`: proves behaviour 15. Load `Path(__file__).parents[1] / "episodes/2026-12-22-pilot/script.json"` as UTF-8 JSON; monkeypatch `stage.story_band` and `stage._plate` to record calls; call `stage.Show(pilot).frame(stage.LEAD + 1)`; assert `bands == [("Ars Technica", "Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.")]` and `plates == []`.
- [ ] Existing `test_hook_band_draws_amber_strip` and `test_the_end_card_shows_the_question` in the same file remain unchanged and pass, proving behaviours 12 and 13.
- [ ] Any other observable check: `ruff check shows` exits 0.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py -v
ruff check shows
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- `look.fit_lines` may not break the unbroken 120-`W` sentence as expected; the phase 2 `test_120_letter_sentences_stay_inside_the_story_strip` catches that immediately.
- Pixel checks can be brittle around anti-aliased text and outlines; the phase 2 test samples only interior fill points and uses the declared `STORY_BAND`, `CREAM`, and `AMBER` values.
- `Show.stills()` must frame each segment after the hook for the “every segment” test; existing stage tests already pin one still per segment, and the phase 2 test fails loudly if stills frames before the hook.
- `sources.FEEDS` shape is taken from the facts as “first entries”; the phase 1 `test_banner_sources_match_feeds` and the Open questions note catch any mismatch without changing `sources.py`.
- Updating `valid_script()`’s logline could hide an old expectation; the full `test_safe_mode_script.py` run and the final whole suite catch that.
- The pilot must remain byte-identical between its two copies and change only `logline`; phase 1’s existing pilot test and inline approved-tag check catch both.

## Open questions
- Assumption: `sources.FEEDS` entries expose the source name as their first element, because the facts call these the “first entries” of `sources.FEEDS`. The phase 1 test uses `tuple(feed[0] for feed in sources.FEEDS[:3])`; if the actual file uses mappings, use its existing source-name accessor without editing `sources.py`.
- Assumption: `Show.stills()` frames each segment after its hook, as the existing one-image-per-segment test implies. If it does not, the phase 2 “every segment” test must use the same segment-time helper that the existing stage tests use and add `stage.LEAD + 1` to that time.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/014-clear-safe-mode-piece-1-the/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/014-clear-safe-mode-piece-1-the`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

