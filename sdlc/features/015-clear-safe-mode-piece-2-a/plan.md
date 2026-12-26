<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/safe-mode-clear.md#rules-for-every-piece,docs/safe-mode-clear.md#facts-the-plan-must-not-guess,docs/safe-mode-clear.md#done,docs/safe-mode-clear.md#piece-2@1c73c8c -->
## Approach
One phase adds `checks.first_name` and the opening-name refusal to `checks.py`, adds the `A VIEWER WHO KNOWS NOTHING` prompt part and the revised `CRAFT` sentence to `prompts.py`, and extends the existing script tests to prove every approved example, the pilot, and the 2026-12-25 smoke-alarm episode; no pilot or committed episode is edited.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| The prompt has an `A VIEWER WHO KNOWS NOTHING` part after `FACTS`, and the `CRAFT` sentence becomes “The first two lines are plain, then a laugh about every ten seconds.” | 20, 21, 22, 23, 24, 25 | Phase 1 |
| The check finds a company or product name from the banner under the approved rules: at least 3 letters, capitalized inside the sentence rather than at its start or after `.`, `!`, `?`, `:`, `…`, an opening quote or bracket; it may also come from a section’s lines; a final `'s` or `’s` is dropped; “Norbert” is never the name; and no qualifying name returns nothing. | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 | Phase 1 |
| When a banner has such a name, the set is refused unless one of its first two lines uses that name as a whole word in any case; the refusal tells the model to name it there and to say what happened in plain words. A banner with no name adds no such refusal, and the first two lines are counted across the whole set. | 12, 13, 14, 15, 16, 17 | Phase 1 |
| The approved examples pass: “Google” is found in `A Google smoke alarm says it has expired.` when the facts say the alarm was a Google Nest Protect; sentence-starting “Only” and “The” are never names; `Microsoft's` is found as `Microsoft` even when the facts only start a sentence with it; a name in line 1 or 2 passes, in line 3 is refused, and matching is case-insensitive; the pilot passes. | 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 15, 16, 18 | Phase 1 |
| The 2026-12-25 smoke-alarm episode with the logline `Ars Technica: A Google smoke alarm says it has expired.` gets the refusal because its first two lines never say Google. | 19 | Phase 1 |
| The existing tests still pass. | 26 | Phase 1 |

## Phase 1: A plain opening and a named opener
<!-- phase: 1 -->
<!-- targets: shows/tech-daily/checks.py, shows/tech-daily/prompts.py, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/episodes/**, docs/safe-mode/pilot/**, shows/tech-daily/stage.py, shows/tech-daily/sources.py, shows/tech-daily/README.md -->

**Goal:** A reviewer can see that Safe Mode refuses a script whose banner names a company or product unless one of the set’s first two lines names it, and that the prompt asks for that plain opening.

**Changes:**
- `shows/tech-daily/checks.py`: add the private regex and helpers, then add `first_name(sentence: str, facts: dict) -> str` and call it from `problems`.
  - Add near the existing module constants:
    ```python
    _NAME = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)
    _OPENERS = set('.!?:…"\'“‘([{<')
    ```
  - Add after `banner(...)`:
    ```python
    def _without_possessive(word: str) -> str:
        """Drop a final 's or ’s, keeping the rest as it is."""
        return re.sub(r"['’][sS]$", "", word)


    def _candidate_name(match: re.Match[str], text: str) -> str | None:
        """The name a word could be, before checking where it stands."""
        word = _without_possessive(match.group(0))
        if sum(character.isalpha() for character in word) < 3 or word.lower() == "norbert":
            return None
        return word if word[:1].isupper() else None


    def _inside(match: re.Match[str], text: str) -> bool:
        """Whether the word stands inside a sentence, not at its start or after a stopping mark."""
        before = text[:match.start()].rstrip()
        return bool(before) and before[-1] not in _OPENERS


    def _inside_names(text: str) -> list[str]:
        """Every qualifying name inside a sentence of text, in order."""
        return [name for match in _NAME.finditer(text)
                if (name := _candidate_name(match, text)) and _inside(match, text)]


    def _has_name(text: str, name: str) -> bool:
        """Whether text has name as a whole word, in any case."""
        return re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text, re.IGNORECASE) is not None


    def _line_texts(script: dict) -> list[str]:
        """Every line's text, in the order the set plays."""
        return [line["text"] for segment in script["segments"] for line in segment["lines"]]


    def first_name(sentence: str, facts: dict) -> str:
        """The banner's first company or product name, or "" when it has none."""
        parsed = banner(sentence)
        text = parsed[1] if parsed else sentence
        inside_facts = {name.lower() for section in facts.get("sections", [])
                        for line in section.get("lines", []) for name in _inside_names(line)}
        for match in _NAME.finditer(text):
            name = _candidate_name(match, text)
            if name and (_inside(match, text) or name.lower() in inside_facts):
                return name
        return ""
    ```
  - In `problems`, after `found += _banner_problems(script["logline"], facts)`, add:
    ```python
    if parsed := banner(script["logline"]):
        name = first_name(parsed[1], facts)
        if name and not any(_has_name(text, name) for text in _line_texts(script)[:2]):
            found.append(f"Name {name} in one of the first two lines and say what happened in plain words.")
    ```
  - Keep `first_name` callable with either the banner sentence or the full `"Ars Technica: ..."` logline; `banner(sentence)` strips the source when present.
- `shows/tech-daily/prompts.py`: in `RULES`, insert this part immediately after the existing `FACTS` part and before the next part:
  ```text
  A VIEWER WHO KNOWS NOTHING
  The viewer hasn't read the article or its headline and knows only the banner and what Norbert has said so far. The first two lines say who did what and why it matters, naming the company or the product; a joke may end them. A thing gets its real name before a funny one: "the carbon monoxide sensor", then "the tiny employee who sniffs the air". Never use a phrase, a comparison or a joke of the article or its headline without saying whose it is. What happened to the article's writer happened to "a writer", "they": never to Norbert, and never "he" or "she" unless the facts say so. A segment starts with a fact the viewer hasn't heard, whenever the sections have one left; the same fact isn't told twice, except in the callback. Before answering, read the set as that viewer, and rewrite every line that needs something not said yet.
  ```
  In `CRAFT`, replace the exact substring `"The first line is plain: what happened, for someone who knows no tech."` with `"The first two lines are plain, then a laugh about every ten seconds."`.
- `shows/tech-daily/tests/test_safe_mode_script.py`: add these helpers near the existing script helpers, using the file’s existing `line`, `valid_facts`, and `valid_script` imports:
  ```python
  def _google_facts():
      facts = valid_facts()
      facts["sections"] = [{"title": "Ars Technica: A Google smoke alarm says it has expired. (2026-12-25)",
                            "lines": ["The alarm was a Google Nest Protect"]}]
      return facts


  def _set(texts, logline="Ars Technica: A Google smoke alarm says it has expired."):
      script = valid_script()
      script["logline"] = logline
      script["segments"] = [{"hook": "A hook for the set.", "lines": [line(text=text) for text in texts]}]
      return script
  ```
  Add these tests:
  ```python
  def test_first_name_finds_google_from_banner_or_facts():
      facts = _google_facts()
      assert checks.first_name("A Google smoke alarm says it has expired.", facts) == "Google"
      assert checks.first_name("Ars Technica: A Google smoke alarm says it has expired.", facts) == "Google"


  def test_first_name_ignores_sentence_starting_only_and_the():
      facts = valid_facts()
      facts["sections"] = [{"title": "Ars Technica: Smoke alarm (2026-12-25)", "lines": []}]
      assert checks.first_name("Only smoke alarms expire.", facts) == ""
      assert checks.first_name("The smoke alarm expires.", facts) == ""


  def test_first_name_drops_possessive_and_uses_facts_for_a_banner_first_word():
      facts = valid_facts()
      facts["sections"] = [{"title": "Ars Technica: Microsoft smoke alarm (2026-12-25)",
                            "lines": ["Microsoft makes smoke alarms."]}]
      assert checks.first_name("A smoke alarm from Microsoft's line says it has expired.", facts) == "Microsoft"
      assert checks.first_name("A smoke alarm from Microsoft’s line says it has expired.", facts) == "Microsoft"
      facts["sections"] = [{"title": "Ars Technica: Google smoke alarm (2026-12-25)",
                            "lines": ["The alarm was a Google Nest Protect"]}]
      assert checks.first_name("Google's smoke alarm says it has expired.", facts) == "Google"


  def test_first_name_returns_first_banner_name_and_rejects_short_norbert_empty():
      facts = valid_facts()
      facts["sections"] = []
      assert checks.first_name("A Google and Microsoft smoke alarm says it has expired.", facts) == "Google"
      assert checks.first_name("A Go smoke alarm says it has expired.", facts) == ""
      assert checks.first_name("A Norbert smoke alarm says it has expired.", facts) == ""
      assert checks.first_name("A Norbert's smoke alarm says it has expired.", facts) == ""
      assert checks.first_name("", facts) == ""
      assert checks.first_name("Only smoke alarms expire.", {"sections": []}) == ""


  @pytest.mark.parametrize("sentence", [
      "A smoke alarm. Google says it expired.",
      "A smoke alarm! Google says it expired.",
      "A smoke alarm? Google says it expired.",
      "A smoke alarm: Google says it expired.",
      "A smoke alarm… Google says it expired.",
      "A smoke alarm (Google says it expired).",
      "\"Google says it expired.\"",
  ])
  def test_first_name_ignores_a_name_after_a_stopping_mark_or_quote(sentence):
      facts = valid_facts()
      facts["sections"] = []
      assert checks.first_name(sentence, facts) == ""


  def test_problems_accepts_name_in_first_or_second_line_and_any_case():
      facts = _google_facts()
      assert checks.problems(_set(["Google says the alarm expired.", "A second line."]), facts, "en") == []
      assert checks.problems(_set(["A smoke alarm expired.", "google says so."]), facts, "en") == []


  def test_problems_checks_the_first_two_lines_across_segments():
      facts = _google_facts()
      script = valid_script()
      script["logline"] = "Ars Technica: A Google smoke alarm says it has expired."
      script["segments"] = [
          {"hook": "One thing.", "lines": [line(text="A smoke alarm expired.")]},
          {"hook": "Two things.", "lines": [line(text="Google says so.")]},
      ]
      assert checks.problems(script, facts, "en") == []


  def test_problems_refuses_when_name_is_only_in_third_line():
      facts = _google_facts()
      found = checks.problems(_set(["A smoke alarm expired.", "It was a bad day.", "Google says so."]), facts, "en")
      assert len(found) == 1
      assert "Google" in found[0]
      assert "first two lines" in found[0]
      assert "plain words" in found[0]


  def test_problems_asks_nothing_when_banner_has_no_name():
      facts = valid_facts()
      assert checks.problems(_set(["A smoke alarm expired.", "A second line."],
                                  logline="Ars Technica: Only smoke alarms expire."), facts, "en") == []


  def test_problems_reports_the_smoke_alarm_episode():
      root = Path(__file__).parents[3]
      script = json.loads((root / "shows/tech-daily/episodes/2026-12-25-your-smoke-alarm-expires/script.json").read_text())
      facts = json.loads((root / "shows/tech-daily/episodes/2026-12-25-your-smoke-alarm-expires/facts.json").read_text())
      found = checks.problems(script, facts, "en")
      assert any("Google" in problem and "first two lines" in problem and "plain words" in problem
                 for problem in found)


  def test_pilot_still_passes_with_the_opening_rule():
      root = Path(__file__).parents[3]
      script = json.loads((root / "shows/tech-daily/episodes/2026-12-22-pilot/script.json").read_text())
      facts = json.loads((root / "shows/tech-daily/episodes/2026-12-22-pilot/facts.json").read_text())
      assert checks.problems(script, facts, "en") == []


  def test_prompt_has_the_viewer_who_knows_nothing_part_after_facts():
      rules = prompts.RULES
      assert rules.index("A VIEWER WHO KNOWS NOTHING") > rules.index("FACTS")
      for phrase in ("hasn't read the article or its headline", "banner", "what Norbert has said so far",
                     "The first two lines say who did what and why it matters", "naming the company or the product",
                     "a joke may end them", "real name before a funny one", "whose it is", "a writer", "they",
                     "never Norbert", "unheard fact", "callback", "read the set as that viewer", "rewrite"):
          assert phrase in rules


  def test_craft_has_the_two_plain_lines_sentence():
      assert "The first two lines are plain, then a laugh about every ten seconds." in prompts.CRAFT
      assert "The first line is plain: what happened, for someone who knows no tech." not in prompts.CRAFT
  ```
  If `json` or `Path` is not already imported in this test file, add `import json` and `from pathlib import Path` at the top. Use the file’s existing `checks` and `prompts` imports.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_first_name_finds_google_from_banner_or_facts`: proves spec behaviours 1 and 11; asserts `"Google"` from `"A Google smoke alarm says it has expired."` with facts line `"The alarm was a Google Nest Protect"`, and from the full `"Ars Technica: ..."` logline. No fixtures; local dicts only.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_first_name_ignores_sentence_starting_only_and_the`: proves behaviours 2 and 7; asserts `""` for `"Only smoke alarms expire."` and `"The smoke alarm expires."`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_first_name_drops_possessive_and_uses_facts_for_a_banner_first_word`: proves behaviours 3, 4, and 5; asserts `"Microsoft"` from straight and curly possessives inside the banner though facts only start with `Microsoft`, and `"Google"` when the banner starts `Google's` but facts contain `Google` inside `"The alarm was a Google Nest Protect"`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_first_name_returns_first_banner_name_and_rejects_short_norbert_empty`: proves behaviours 6, 8, 9, 10, and 11; asserts first name `"Google"` from `"A Google and Microsoft ..."`, `""` for two-letter `Go`, `""` for `Norbert` and `Norbert's`, `""` for empty text, and `""` with `{"sections": []}`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_first_name_ignores_a_name_after_a_stopping_mark_or_quote`: proves behaviour 7; parametrizes `.`, `!`, `?`, `:`, `…`, `(`, and opening quote, and asserts `""` for each. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_problems_accepts_name_in_first_or_second_line_and_any_case`: proves behaviours 12, 13, and 16; asserts no problems when line 1 says `Google` or line 2 says `google`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_problems_checks_the_first_two_lines_across_segments`: proves behaviour 14; asserts no problems when segment 1 has one non-name line and segment 2’s first line says `Google`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_problems_refuses_when_name_is_only_in_third_line`: proves behaviour 15; asserts exactly one problem, containing `Google`, `first two lines`, and `plain words`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_problems_asks_nothing_when_banner_has_no_name`: proves behaviour 17; asserts `[]` for `"Ars Technica: Only smoke alarms expire."` with no name in the first two lines. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_problems_reports_the_smoke_alarm_episode`: proves behaviour 19; loads the committed `2026-12-25-your-smoke-alarm-expires` `script.json` and `facts.json` with `Path` and `json`, and asserts an opening-name problem for `Google`. No network, no server, no teardown.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_pilot_still_passes_with_the_opening_rule`: proves behaviour 18; loads the committed pilot `script.json` and `facts.json`, and asserts `checks.problems(...) == []`. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_prompt_has_the_viewer_who_knows_nothing_part_after_facts`: proves behaviours 20, 21, 22, 23, and 24; asserts the new heading index is after `FACTS` and requires the approved phrases. No fixtures.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, test `test_craft_has_the_two_plain_lines_sentence`: proves behaviour 25; asserts the new sentence is in `prompts.CRAFT` and the old first-line sentence is absent. No fixtures.
- [ ] The existing tests in `shows/tech-daily/tests/test_safe_mode_script.py` still pass unchanged in behaviour, proving spec behaviour 26 together with the focused verify command.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- False positives from source names or sentence-start words: `first_name` strips `"Ars Technica: "` through `banner(...)`, and the full-logline test plus the smoke-alarm episode test catch a regression.
- Whole-word and possessive matching mistakes: straight and curly possessive tests, the case-insensitive line tests, and the third-line refusal test catch this.
- Existing exact-problem tests breaking because the valid script gains an extra opening problem: the valid script’s banner starts `Strava` and has no inside name evidence, so `first_name` returns `""`; the existing valid-script tests and the pilot test catch any accidental extra refusal.
- Prompt part inserted after the wrong heading: `test_prompt_has_the_viewer_who_knows_nothing_part_after_facts` checks that the new heading is after `FACTS`.
- Editing a committed episode or pilot by accident: those paths are frozen, and the phase only reads them from their committed files.
- The smoke-alarm episode path or content changing: `test_problems_reports_the_smoke_alarm_episode` reads the committed episode directly and fails if it no longer yields the `Google` opening-name problem.

## Open questions
None. The spec’s assumed refusal wording is adopted exactly: `Name {name} in one of the first two lines and say what happened in plain words.`

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/015-clear-safe-mode-piece-2-a/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/015-clear-safe-mode-piece-2-a`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

