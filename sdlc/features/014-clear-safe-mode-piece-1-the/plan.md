<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#piece-1@0581290 -->
## Approach
Add banner parsing and three refusals in `checks.py`, draw and select a story band in `stage.py`, then update the pilot, prompt and README. Keep the engine, workflows, other shows and all old episodes untouched; old or missing loglines still fall back to the Safe Mode plate.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `banner` accepts only `<source>: <sentence>`, where the source is one of Ars Technica, TechCrunch or Hacker News and the sentence is 1–120 letters; a missing source, an unknown source, and a 121-letter sentence produce no banner, with tests for each case. | 1, 2, 3, 4 | Phase 1 |
| `checks.problems` gives one corrective sentence for each new refusal: a logline not starting with an allowed source from the facts plus a colon and space, a sentence over 120 letters with its length, and any logline containing the word “Norbert”. | 5, 6, 7 | Phase 1 |
| During playback, the story band appears at the top after the hook in every segment, with a cream strip, an amber block containing “The story” and the source, and the sentence in ink; an old long/Norbert logline or no logline still shows the Safe Mode plate, and the hook band and end card are unchanged. | 8, 9, 10, 12, 13 | Phase 2 |
| A 120-letter sentence of “W”s and an ordinary 120-letter sentence stay inside the strip and off the amber block. | 11 | Phase 2 |
| The pilot script in both copies changes only its logline to `Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.` and shows the banner; the prompt rule and README describe the banner as the logline; `ruff check shows` is clean; no other committed episode changes. | 14, 15, 16, 17, 18, 19 | Phase 3 |
| The existing tests still pass. | 20 | Phase 3 |

## Phase 1: Banner parsing and refusals
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/stage.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/episodes/2026-12-22-pilot/script.json, docs/safe-mode/pilot/script.json, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_stage.py -->

**Goal:** A reviewer can call `checks.banner` and `checks.problems` and see the new acceptance and refusal rules working, with existing script tests still passing.

**Changes:**
- `shows/tech-daily/checks.py`: add the two constants and `banner` exactly as follows, after the existing `CARDS` constant and before `HOOK`:

  ```python
  BANNER = 120
  SOURCES = ("Ars Technica", "TechCrunch", "Hacker News")


  def banner(logline: str) -> tuple[str, str] | None:
      for source in SOURCES:
          prefix = f"{source}: "
          if logline.startswith(prefix):
              sentence = logline[len(prefix):]
              return (source, sentence) if 1 <= len(sentence) <= BANNER else None
      return None
  ```

- `shows/tech-daily/checks.py`: keep the existing hook and `BORROWED` checks. After the existing `found` hook list is built and before the `everything`/`BORROWED` computation, append the new logline problems in this order:

  ```python
  allowed = []
  for section in facts["sections"]:
      title = section["title"]
      if ": " in title:
          name = title.split(": ", 1)[0]
          if name not in allowed:
              allowed.append(name)

  logline = script["logline"]
  if not any(logline.startswith(f"{name}: ") for name in allowed):
      found.append("Start the logline with one of these source names, a colon and a space: " + ", ".join(allowed) + ".")
  else:
      source = next(name for name in allowed if logline.startswith(f"{name}: "))
      sentence = logline[len(source) + 2:]
      if len(sentence) > BANNER:
          found.append(f"The logline sentence is {len(sentence)} letters; write a sentence of {BANNER} letters or fewer.")

  if "Norbert" in logline:
      found.append("The logline must be only the news and must not contain Norbert.")
  ```

- `shows/tech-daily/tests/test_safe_mode_script.py`: change only `valid_script()`’s `"logline"` value from `"A short set."` to `"Ars Technica: A short set."`. Leave every other key, value and assertion unchanged.
- `shows/tech-daily/tests/test_safe_mode_script.py`: add `sources` to the imports in the same import style the file already uses for `checks`.
- `shows/tech-daily/tests/test_safe_mode_script.py`: add a helper:

  ```python
  def _script_with_logline(logline: str) -> dict:
      script = valid_script()
      script["logline"] = logline
      return script


  def _feed_name(feed):
      return feed[0] if isinstance(feed, (list, tuple)) else feed["name"]
  ```

- Add these tests at the end of `shows/tech-daily/tests/test_safe_mode_script.py`:
  - `test_banner_accepts_all_sources_at_120_letters`
  - `test_banner_accepts_one_letter_sentence`
  - `test_banner_rejects_missing_source`
  - `test_banner_rejects_unknown_source`
  - `test_banner_rejects_empty_sentence`
  - `test_banner_rejects_121_letters`
  - `test_sources_match_first_feeds`
  - `test_problems_requires_allowed_source_prefix`
  - `test_problems_reports_121_letter_sentence`
  - `test_problems_rejects_norbert`
  - `test_valid_script_still_has_no_problems`

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_accepts_all_sources_at_120_letters`: parametrize over `checks.SOURCES`; assert `checks.banner(f"{source}: " + "W" * checks.BANNER) == (source, "W" * checks.BANNER)`. Proves spec behaviour 1.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_accepts_one_letter_sentence`: assert `checks.banner("Ars Technica: W") == ("Ars Technica", "W")`. Proves spec behaviour 1 lower bound.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_missing_source`: assert `checks.banner("A short set.") is None` and `checks.banner("Ars Technica without a colon") is None`. Proves spec behaviour 2.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_unknown_source`: assert `checks.banner("The Verge: A short set.") is None`. Proves spec behaviour 2.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_empty_sentence`: assert `checks.banner("Ars Technica: ") is None`. Proves spec behaviour 3.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_banner_rejects_121_letters`: assert `checks.banner("TechCrunch: " + "W" * 121) is None`. Proves spec behaviour 3.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_sources_match_first_feeds`: assert `checks.SOURCES == tuple(_feed_name(feed) for feed in sources.FEEDS[:3])`. Proves spec behaviour 4.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_requires_allowed_source_prefix`: use `_script_with_logline("A short set.")`; assert `checks.problems(script, valid_facts(), "en") == ["Start the logline with one of these source names, a colon and a space: Ars Technica."]`. Proves spec behaviour 5.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_reports_121_letter_sentence`: use `_script_with_logline("Ars Technica: " + "W" * 121)`; assert `checks.problems(script, valid_facts(), "en") == ["The logline sentence is 121 letters; write a sentence of 120 letters or fewer."]`. Proves spec behaviour 6.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_problems_rejects_norbert`: use `_script_with_logline("Ars Technica: Norbert says the recap costs $80.")`; assert `checks.problems(script, valid_facts(), "en") == ["The logline must be only the news and must not contain Norbert."]`. Proves spec behaviour 7.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_valid_script_still_has_no_problems`: assert `checks.problems(valid_script(), valid_facts(), "en") == []` after the helper logline update.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Story band on stage
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/stage.py, shows/tech-daily/tests/test_safe_mode_story_band.py -->
<!-- frozen: shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/episodes/2026-12-22-pilot/script.json, docs/safe-mode/pilot/script.json, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_show.py -->

**Goal:** After the hook, a valid logline draws the approved story band instead of the Safe Mode plate; invalid or missing loglines still draw the plate, and the hook and end card tests stay unchanged.

**Changes:**
- `shows/tech-daily/stage.py`: change the neighbour import to `from . import checks, look`.
- `shows/tech-daily/stage.py`: add `STORY_BAND = (170, 14, 1110, 96)` near the existing stage constants.
- `shows/tech-daily/stage.py`: add this helper and drawing function; use the existing `Image` and `ImageDraw` imports:

  ```python
  def _centre_text(d: ImageDraw.ImageDraw, text: str, font, box: tuple[int, int, int, int]) -> None:
      left, top, right, bottom = d.textbbox((0, 0), text, font=font)
      width, height = right - left, bottom - top
      x = box[0] + (box[2] - box[0] - width) // 2 - left
      y = box[1] + (box[3] - box[1] - height) // 2 - top
      d.text((x, y), text, font=font, fill=look.INK)


  def story_band(img: Image.Image, source: str, sentence: str) -> None:
      x, y, w, h = STORY_BAND
      d = ImageDraw.Draw(img)
      d.rounded_rectangle((x, y, x + w, y + h), radius=8, fill=look.CREAM, outline=look.INK, width=4)
      d.rounded_rectangle((x, y, x + 150, y + h), radius=8, fill=look.AMBER, outline=look.INK, width=4)
      _centre_text(d, "The story", look.font(22, bold=True), (x, y + 8, x + 150, y + 48))
      _centre_text(d, source, look.font(16, bold=False), (x, y + 48, x + 150, y + h - 8))
      font, lines, step = look.fit_lines(d, sentence, w - 150 - 40, 70, 25, least=14, bold=True)
      top = y + (h - step * len(lines)) // 2
      for i, line in enumerate(lines):
          d.text((x + 150 + 20, top + i * step), line, font=font, fill=look.INK)
  ```

- `shows/tech-daily/stage.py`, `Show.__init__`: add exactly:

  ```python
  self.banner = checks.banner(script.get("logline", ""))
  ```

- `shows/tech-daily/stage.py`, `Show.frame`: change only the `elif t > LEAD:` branch from `_plate(img)` to:

  ```python
  elif t > LEAD:
      if self.banner is not None:
          story_band(img, *self.banner)
      else:
          _plate(img)
  ```

  Leave the hook branch, caption logic and end card untouched.

- Create `shows/tech-daily/tests/test_safe_mode_story_band.py`. Use the same import style as `shows/tech-daily/tests/test_safe_mode_stage.py` for `stage`, `look`, `checks` and `Image`/`ImageDraw`. Add a `FakeDraw` recorder with `rounded_rectangle`, `text` and `textbbox` methods that return `(0, 0, 10, 10)` from `textbbox`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_story_band_draws_cream_strip_amber_block_and_text`: monkeypatch `stage.look` to a `SimpleNamespace(CREAM="cream", AMBER="amber", INK="ink", font=lambda size, bold=True: f"{size}-{bold}", fit_lines=lambda *args, **kwargs: ("fit", ["one", "two"], 20))` and `stage.ImageDraw.Draw` to return `FakeDraw`; call `stage.story_band(fake_img, "Ars Technica", "A short set.")`. Assert the first `rounded_rectangle` uses `STORY_BAND`, radius 8, fill `"cream"`, outline `"ink"`, width 4; the second uses `(x, y, x + 150, y + h)`, fill `"amber"`, outline `"ink"`, width 4. Assert recorded texts include `"The story"` with font `"22-True"`, `"Ars Technica"` with font `"16-False"`, and fitted lines with font `"fit"`, fill `"ink"`. Assert `fit_lines` was called with width `920`, height `70`, start `25`, `least=14`, `bold=True`. Proves spec behaviour 9.
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_story_band_fits_120_letter_sentences_inside_strip_and_right_of_amber`: parametrize over `"W" * 120` and `("The quick brown fox jumps over the lazy dog. " * 3)[:120]`. Create `Image.new("RGB", (1400, 200), (0, 0, 0))`, call `stage.story_band`, then recompute `look.fit_lines(d, sentence, 920, 70, 25, least=14, bold=True)`. For every returned line, assert `d.textbbox((x + 150 + 20, 0), line, font=font)[0] >= x + 150` and `[2] <= x + STORY_BAND[2] - 20`. Proves spec behaviour 11.
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_show_draws_story_band_after_hook_for_valid_logline`: load the pilot script with `json.loads(Path("shows/tech-daily/episodes/2026-12-22-pilot/script.json").read_text())`, set `script["logline"] = "Ars Technica: A short set."`, monkeypatch `stage.story_band` and `stage._plate` to record calls. Call `stage.Show(script).frame(stage.LEAD + 1.0)`. Assert `story_band` was called once with `("Ars Technica", "A short set.")` and `_plate` was not called. Proves spec behaviours 8 and 9 integration.
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_show_draws_plate_after_hook_for_old_logline`: same pilot script but set `"logline"` to `"A long old logline with Norbert."`; call `frame(stage.LEAD + 1.0)`; assert `_plate` called and `story_band` not called. Proves spec behaviour 10.
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_show_draws_plate_after_hook_without_logline`: remove `"logline"` with `script.pop("logline", None)`; call `frame(stage.LEAD + 1.0)`; assert `_plate` called and `story_band` not called. Proves spec behaviour 10.
- [ ] `shows/tech-daily/tests/test_safe_mode_story_band.py`, `test_hook_band_is_unchanged`: with a valid logline, monkeypatch `stage.hook_band`, `stage.story_band` and `stage._plate`; call `show.frame(0.0)`. Assert `hook_band` was called and the other two were not. Existing frozen `shows/tech-daily/tests/test_safe_mode_show.py` continues to cover the end card unchanged; it is run by Verify. Proves spec behaviours 12 and 13 together with the frozen tests.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_story_band.py shows/tech-daily/tests/test_safe_mode_stage.py shows/tech-daily/tests/test_safe_mode_show.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Pilot, prompt and README
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/prompts.py, shows/tech-daily/README.md, shows/tech-daily/episodes/2026-12-22-pilot/script.json, docs/safe-mode/pilot/script.json, shows/tech-daily/tests/test_safe_mode_banner_content.py -->
<!-- frozen: shows/tech-daily/checks.py, shows/tech-daily/stage.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_story_band.py -->

**Goal:** The pilot carries the exact banner logline in both copies, the prompt and README describe it, no other episode changes, and all tech-daily tests plus lint pass.

**Changes:**
- `shows/tech-daily/prompts.py`: append this paragraph to the existing `RULES` text, immediately before its final newline:

  ```text
  The logline is the banner on screen: write the source's name exactly as the section's title has it, then a colon and a space, then one plain sentence of at most 120 letters. Say who did what, with the company's or product's name and the number that matters. No joke, no Norbert, and understandable without the article or its headline.
  ```

- `shows/tech-daily/README.md`: add this sentence as its own paragraph after the existing show description:

  ```text
  The story banner at the top is the script's `logline`: the source, a colon, and one plain sentence of the news.
  ```

- `shows/tech-daily/episodes/2026-12-22-pilot/script.json`: change only the top-level `"logline"` value to:

  ```text
  Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.
  ```

  Keep every other key, value, indentation and trailing newline exactly as it is.

- `docs/safe-mode/pilot/script.json`: after editing the shows copy, copy the exact bytes of `shows/tech-daily/episodes/2026-12-22-pilot/script.json` over this file so the two files remain byte-identical.

- Create `shows/tech-daily/tests/test_safe_mode_banner_content.py`. Use `from __future__ import annotations`, `json`, `subprocess`, `Path`, and the same import style as the adjacent tests for `checks`, `prompts` and `stage`. Define `TAG = "sdlc/014-clear-safe-mode-piece-1-the/approved"`, `SHOW_PILOT = Path("shows/tech-daily/episodes/2026-12-22-pilot/script.json")`, `DOCS_PILOT = Path("docs/safe-mode/pilot/script.json")`, `FACTS = Path("shows/tech-daily/episodes/2026-12-22-pilot/facts.json")`, and the exact logline constant. Add helper `_git_show(path: str) -> str` using `subprocess.run(["git", "show", f"{TAG}:{path}"], check=True, capture_output=True, text=True).stdout`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_pilot_copies_are_byte_identical_and_have_exact_logline`: assert `SHOW_PILOT.read_bytes() == DOCS_PILOT.read_bytes()` and `json.loads(SHOW_PILOT.read_text())["logline"] == "Ars Technica: Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way."`. Proves spec behaviour 14.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_pilot_logline_makes_banner_and_passes_problems`: load the pilot script and facts; assert `checks.banner(script["logline"]) == ("Ars Technica", "Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.")` and `checks.problems(script, facts, "en") == []`. Proves spec behaviours 14 and 15.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_pilot_show_draws_story_band_after_hook`: monkeypatch `stage.story_band` and `stage._plate`; construct `stage.Show(script)` from the pilot script and call `show.frame(stage.LEAD + 1.0)`. Assert `story_band` was called once with `("Ars Technica", "Strava shows your yearly recap only if you pay $80 a year, so a man in Mumbai built another way.")` and `_plate` was not called. Proves spec behaviour 15.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_pilot_only_logline_changed_from_approved_tag`: for both pilot paths, load `json.loads(_git_show(str(path)))` and `json.loads(path.read_text())`; pop `"logline"` from each and assert the remaining dictionaries are equal. Proves spec behaviour 16 for the pilot.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_no_other_episode_changed_from_approved_tag`: run `subprocess.run(["git", "diff", "--name-only", TAG, "--", "shows/tech-daily/episodes", "docs/safe-mode/pilot"], check=True, capture_output=True, text=True)`; assert `set(output.splitlines()) <= {str(SHOW_PILOT), str(DOCS_PILOT)}`. Proves spec behaviour 16 for other episodes.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_prompt_rule_describes_banner`: assert `prompts.RULES` contains `"The logline is the banner on screen"`, `"at most 120 letters"`, `"No joke, no Norbert"`, and `"understandable without the article or its headline"`. Proves spec behaviour 17.
- [ ] `shows/tech-daily/tests/test_safe_mode_banner_content.py`, `test_readme_describes_banner`: read `shows/tech-daily/README.md`; assert it contains `"The story banner at the top is the script's `logline`"`. Proves spec behaviour 18.
- [ ] Observable check: `ruff check shows` exits 0. Proves spec behaviour 19.
- [ ] Observable check: `python -m pytest shows/tech-daily/tests -q` passes, including the existing frozen tests, so the existing tests still pass and the pilot’s existing `scripts.check` coverage runs. Proves spec behaviour 20.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests -q
ruff check shows
test -z "$(git diff --name-only sdlc/014-clear-safe-mode-piece-1-the/approved -- shows/tech-daily/episodes docs/safe-mode/pilot | grep -v -E '^(shows/tech-daily/episodes/2026-12-22-pilot/script.json|docs/safe-mode/pilot/script.json)$' || true)"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- Phase 1 changes `valid_script()`’s logline. If another existing test asserted the old literal, Phase 1’s Verify fails immediately; update only that helper and keep all assertions.
- Phase 2 assumes the existing `look` cream, amber and ink constants are named `look.CREAM`, `look.AMBER` and `look.INK`. The Phase 2 fake-draw test catches a wrong name; if `look.py` uses different names for the same colours, use those names and keep the fake object in sync.
- Phase 2 changes the `Show.frame` branch. The frozen stage/show tests run in Phase 2 Verify and catch hook, plate or end-card regressions.
- Phase 3 copies one pilot script over the other. The byte-identity test catches any formatting drift, and the approved-tag diff test catches changes to any other episode.

## Open questions
The provided facts do not list the exact colour constant names in `shows/tech-daily/look.py`. The plan uses `look.CREAM`, `look.AMBER` and `look.INK` for the approved cream, amber and ink colours; if that file uses different names for those same colours, use those names and keep the Phase 2 fake `look` object in sync. No new colour values are introduced.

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

