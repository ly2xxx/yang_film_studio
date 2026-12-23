<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-6@e0b7d1a -->
## Approach
Replace Safe Mode’s local two-job workflow with one pinned call to the shared engine, add the install/conftest bridge, move the feed/prompt/check code into engine-facing modules, then move stage/look onto `vdlc_shows.timing`, record the by-hand comparison, and delete the old `safemode/` package and requirements. Each phase keeps the repository runnable and proves itself with Safe Mode tests.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `.github/workflows/safe-mode.yml` is the short caller built from the engine’s `templates/show.yml` and calls `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`: 18:17 UTC, the existing `issue`, `pick`, `note` form, the same who-may-pick and concurrency rules, one `show` job with `show: shows/tech-daily`, each secret passed only by name, and nothing a person or the model writes inside a `run:`. `shows/tech-daily/install.sh` reads that commit from the workflow, installs the engine into `.vdlc-engine` with the command it is given, and is used by `safe-mode-tests.yml`, which no longer needs ffmpeg; `tests/conftest.py` puts `.vdlc-engine` on `sys.path` or says to run `install.sh`. | 1–11 | 1 |
| `show.toml` and `sources.py`, `prompts.py`, `checks.py`, `stage.py` and `look.py` give the engine Safe Mode’s exact settings and behavior: Norbert, `safe-mode`, English, 120 to 185 seconds, `min_words` 90, voice `bm_daniel`, `[aloud]` from `SPELLED` and `SAID`, and `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`; `sources.py` with `read(now=None)` and warnings through `report.warning`; `items` leaving out made stories, `facts` naming what has left the feeds, `arrange` without the model using Ars Technica items with 90 words newest first and moving the first other story to the top after an AI episode, and `mark` writing `<day> ai\|other <keys>`; both prompts and the issue opening word for word; the cards, `HOOK` 40, `BORROWED`, no hook in capitals and `describe`; timing from `vdlc_shows.timing` and `host_sheet`; and no `feeds.py`, `voice.py` or `book.py` remains in the show folder. | 12–24 | 2 and 3 |
| Before the old code is deleted, the comparison holds and is noted in `build-log.md`: 300 topics issues, prompts, fact sheets and markers match; 3,000 good and bad scripts get the same verdict; every twelfth frame of three episodes and both committed PDFs match pixel for pixel; only the intended differences remain (the no-model list stops at 8 stories, Norbert’s name is no longer among the names to read, the end card is one line in `script.md`, and scripts say `"lang": "en"`); no test keeps the old code, a corpus or a fixture folder; then `safemode/`, `requirements.in`, `requirements.txt` and the tests of code now owned by the engine are deleted, the moved functions keep their tests, `shows/tech-daily/README.md` is updated, and `docs/safe-mode.md` gets a line saying it describes the first build while its text stays. | 25–29 | 3 |
| Two scheduled evenings of Safe Mode are watched before Piece 7 begins. | manual acceptance | NOT COVERED |
| The existing tests still pass. | 30 | 3, then final whole-suite verification |

## Phase 1: The call
<!-- phase: 1 -->
<!-- targets: .github/workflows/safe-mode.yml, .github/workflows/safe-mode-tests.yml, shows/tech-daily/install.sh, shows/tech-daily/tests/conftest.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: shows/tech-daily/safemode/**, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_episode.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_mail.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** Safe Mode has one pinned engine-caller job and the install/conftest bridge, with the old gating, concurrency, form and secrets preserved and no local shell steps.

**Changes:**
- `.github/workflows/safe-mode.yml`: replace the two local jobs with exactly one job named `show`. Keep the approved-tag workflow’s `workflow_dispatch` inputs `issue`, `pick`, `note`, its `issue_comment` trigger if present, its `permissions`, its top-level `concurrency:` block, and the existing gating `if:` expression from the old `2 · Make the episode` job. Replace the schedule with only `- cron: '17 18 * * *'`. The `show` job must be:
  ```yaml
  jobs:
    show:
      if: <copy the old episode job's if expression exactly>
      uses: ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709
      with:
        show: shows/tech-daily
        issue: ${{ inputs.issue }}
        pick: ${{ inputs.pick }}
        note: ${{ inputs.note }}
      secrets:
        OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}
        MAIL_USERNAME: ${{ secrets.MAIL_USERNAME }}
        MAIL_PASSWORD: ${{ secrets.MAIL_PASSWORD }}
        MAIL_TO: ${{ secrets.MAIL_TO }}
        MAIL_SERVER: ${{ secrets.MAIL_SERVER }}
  ```
  No `steps:`, no `run:`, no `gh pr merge`, no local Safe Mode commands. Use the existing top-level `permissions` block; if the approved-tag file has no top-level block, set `contents: write`, `issues: write`, `pull-requests: write`.
- `.github/workflows/safe-mode-tests.yml`: remove every `ffmpeg` install/package line. Keep the existing Python setup and `uv pip install -r shows/sports-daily/requirements.txt`. Add or keep exactly this engine install step:
  ```yaml
      - run: bash shows/tech-daily/install.sh uv pip install ruff==0.17.8
  ```
- `shows/tech-daily/install.sh`: write this script exactly:
  ```bash
  #!/usr/bin/env bash
  set -euo pipefail

  if [ "$#" -eq 0 ]; then
    echo "usage: bash shows/tech-daily/install.sh <installer command...>" >&2
    exit 2
  fi

  root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
  workflow="$root/.github/workflows/safe-mode.yml"
  engine="$root/.vdlc-engine"
  repo="${VDLC_SHOWS_REPO:-https://github.com/ly2xxx/.vdlc-shows.git}"

  commit="$(sed -n 's/.*vdlc-github-show\.yml@\([0-9a-f]\{40\}\).*/\1/p' "$workflow" | head -n 1)"
  if [ -z "$commit" ]; then
    echo "no vdlc-github-show.yml@<commit> in $workflow" >&2
    exit 2
  fi

  if [ ! -d "$engine/.git" ]; then
    git clone --quiet "$repo" "$engine"
  fi
  git -C "$engine" fetch --quiet origin
  git -C "$engine" checkout --quiet "$commit"

  "$@" -r "$engine/requirements.txt"
  ```
  `VDLC_SHOWS_REPO` is a test seam only; it does not change production behavior.
- `shows/tech-daily/tests/conftest.py`: write:
  ```python
  import sys
  from pathlib import Path

  ENGINE = Path(__file__).resolve().parents[3] / ".vdlc-engine"
  if ENGINE.is_dir():
      sys.path.insert(0, str(ENGINE))
  else:
      class _MissingEngine:
          def find_spec(self, fullname, path=None, target=None):
              if fullname == "vdlc_shows" or fullname.startswith("vdlc_shows."):
                  raise ModuleNotFoundError(
                      "vdlc_shows is missing; run: bash shows/tech-daily/install.sh <installer>"
                  )
              return None
      sys.meta_path.insert(0, _MissingEngine())
  ```
- `shows/tech-daily/tests/test_safe_mode_daily.py`: replace assertions about two local jobs with assertions about the single caller. Keep the existing failure/summary/readme tests only where they still describe the caller; remove tests whose steps are now owned by the engine. Add the tests below.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_only_one_engine_job_at_the_fixed_commit`: loads the workflow with `yaml.safe_load`, asserts `list(workflow["jobs"]) == ["show"]`, asserts `job["uses"] == "ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709"`, asserts `job["with"] == {"show": "shows/tech-daily", "issue": "${{ inputs.issue }}", "pick": "${{ inputs.pick }}", "note": "${{ inputs.note }}"`, asserts `"steps" not in job` and `"run" not in yaml.dump(workflow)`, and asserts `"merge" not in yaml.dump(workflow).lower()`. Proves spec behaviours 1, 3, 5, 7, 8.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_only_the_evening_hour_is_scheduled`: reads the `schedule` under the `on` key (handle PyYAML’s `True` key), asserts the cron list is exactly `["17 18 * * *"]`. Proves spec behaviour 2.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_secrets_are_passed_by_name_and_form_values_are_text`: asserts `job["secrets"]` is exactly the five keys `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER` mapped to `${{ secrets.<NAME> }}`, and the three `with` values above. Proves spec behaviours 3 and 4.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_gating_and_concurrency_are_copied_from_the_approved_workflow`: reads `git show sdlc/012-vdlc-shows-piece-6-safe-mode/approved:.github/workflows/safe-mode.yml` with `subprocess.check_output(..., text=True)`, parses it, asserts the new top-level `concurrency` equals the old top-level `concurrency`, and asserts the new `show` job’s `if` equals the old `2 · Make the episode` job’s `if`. Proves spec behaviour 6.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_safe_mode_tests_use_install_and_have_no_ffmpeg`: reads `.github/workflows/safe-mode-tests.yml` as text, asserts `"bash shows/tech-daily/install.sh"` is present and `"ffmpeg"` is absent. Proves spec behaviour 10.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_install_reads_the_commit_and_calls_the_installer`: creates `tmp_path/repo/.github/workflows/safe-mode.yml` containing `uses: ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`, copies `shows/tech-daily/install.sh` to `tmp_path/repo/shows/tech-daily/install.sh`, puts a fake `git` executable first on `PATH` that on `clone` runs `mkdir -p "$3/.git"` and on `-C` exits 0, and passes a fake installer that writes each argument to `$LOG`. Run with `subprocess.run(["bash", str(script), str(installer)], env={**os.environ, "PATH": f"{fake_bin}:{os.environ['PATH']}", "LOG": str(log)}, check=True)`. Assert `.vdlc-engine/.git` exists and the log contains `-r` and `.vdlc-engine/requirements.txt`. Proves spec behaviour 9 without network.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_conftest_points_at_engine_or_explains`: reads `shows/tech-daily/tests/conftest.py` and asserts it contains `".vdlc-engine"`, `"sys.path.insert"`, and `"install.sh"`. Proves spec behaviour 11.

**Verify:**
```bash
bash -n shows/tech-daily/install.sh
python -m pytest shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: The news and the words
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/show.toml, shows/tech-daily/sources.py, shows/tech-daily/prompts.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py -->
<!-- frozen: shows/tech-daily/safemode/**, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_episode.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_mail.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_write.py -->

**Goal:** Safe Mode’s settings, feeds, prompts and checks are engine-facing modules with the original wording and behavior, and the old `safemode/` files are still present only as the phase-3 deletion source.

**Changes:**
- `shows/tech-daily/show.toml`: create the engine settings file. Use the engine template’s key names if `.vdlc-engine/templates/show.toml` exists; fill these exact values:
  ```toml
  name = "Safe Mode"
  host = "Norbert"
  slug = "safe-mode"
  language = "en"
  seconds = [120, 185]
  min_words = 90
  voice = "bm_daniel"

  [aloud]
  spelled = "SPELLED"
  said = "SAID"

  [book.en]
  sources = "SOURCES"
  original = "ORIGINAL"
  notes = "NOTES"
  ```
  The spec’s word “English” is represented by the engine language code `en`, matching `[book.en]` and the intended `"lang": "en"` script change.
- `shows/tech-daily/sources.py`: move the public feed code from `shows/tech-daily/safemode/feeds.py` and the fact-collection code from `shows/tech-daily/safemode/facts.py` into this top-level module. Keep these exact signatures:
  ```python
  def read(now: dt.datetime | None = None) -> list[dict]
  def items(made: list[str]) -> list[dict]
  def facts(topic: dict) -> dict
  def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]
  def mark(topic: dict, facts: dict, day: str) -> str
  ```
  `read` must not accept a `fetch` argument; tests monkeypatch `sources.get`. Replace old local warning printing with `from vdlc_shows import report` and `report.warning(title, text)`. Keep the old RSS/Ars/TechCrunch/Hacker News parsing helpers and their item keys. `items(made)` builds `done = {part for marker in made for part in marker.split()[-1:]}` and returns `[item for item in read() if item["key"] not in done]`. `facts(topic)` returns a dict containing at least `"sources"`, `"sections"` and `"left"`; `"left"` is the list of topic keys no longer present in `read()`. `arrange` returns `stories` unchanged when `stories` is non-empty; otherwise it filters `items` to `source == "Ars Technica"` and `len(item["text"]) >= 90`, sorts by `item["when"]` newest first, and caps at 8. If any marker in `made` contains `" ai "` when padded with spaces, move the first story with `story.get("ai", False) is False` to index 0. `mark` returns `f"{day} {'ai' if topic.get('ai') else 'other'} {keys}"`, where `keys` is `topic.get("key")` or `" ".join(topic.get("keys", []))`.
- `shows/tech-daily/prompts.py`: move the exact prompt text from `shows/tech-daily/safemode/topics.py` and `shows/tech-daily/safemode/llm.py`. Export:
  ```python
  def topics(items: list[dict]) -> str
  def script(facts: dict, language: str, source: str) -> str
  OPENING = ISSUE_OPENING = "<exact old issue opening>"
  ```
  Do not rewrite, paraphrase or reformat the strings. `topics([])` must still return the full topics prompt. Keep the old issue opening’s punctuation and line breaks exactly.
- `shows/tech-daily/checks.py`: move the card schema, hook constant and checking functions from `shows/tech-daily/safemode/facts.py` and the card-description helpers from `shows/tech-daily/safemode/book.py`. Export:
  ```python
  CARDS: dict
  HOOK: int = 40
  BORROWED
  def problems(script: dict, facts: dict, language: str) -> list[str]
  def describe(card: dict, language: str) -> str
  ```
  Keep the old card keys, old `BORROWED` value and old rejection message for a hook written in capitals.
- `shows/tech-daily/tests/test_safe_mode_sources.py`: create by moving and adapting the relevant tests from `test_safe_mode_feeds.py` and `test_safe_mode_topics.py`; change imports from `safemode.feeds` to `sources` and monkeypatch `sources.get` instead of passing a fake fetch into `read`.
- `shows/tech-daily/tests/test_safe_mode_script.py`: create by moving and adapting the prompt tests from `test_safe_mode_topics.py` and the card/hook tests from `test_safe_mode_numbers.py` and `test_safe_mode_book.py`; change imports to `prompts` and `checks`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_show_toml_has_the_safe_mode_values`: parses `shows/tech-daily/show.toml` with `tomllib.loads(path.read_text())`, asserts `name == "Safe Mode"`, `host == "Norbert"`, `slug == "safe-mode"`, `language == "en"`, `seconds == [120, 185]`, `min_words == 90`, `voice == "bm_daniel"`, `aloud == {"spelled": "SPELLED", "said": "SAID"}`, and `book["en"] == {"sources": "SOURCES", "original": "ORIGINAL", "notes": "NOTES"}`. Proves spec behaviour 12.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_read_keeps_only_last_48_hours_and_three_sources`: reuses the old feed fixtures, monkeypatches `sources.get`, calls `sources.read(now=...)`, and asserts the old keys, sources, sections and 48-hour cutoff. Proves the feed half of spec behaviour 14.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_feed_failure_warns_through_report_and_continues`: monkeypatches `sources.get` to raise for one URL and monkeypatches `vdlc_shows.report.warning` to append `(title, text)` to a list; asserts a warning was recorded and the surviving items are returned. Proves spec behaviour 14.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_all_feeds_failure_returns_empty_without_raising`: makes every `sources.get` call raise; asserts `sources.read(now=...) == []` and no exception. Proves spec behaviour 14.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_items_leaves_out_made_keys`: monkeypatches `sources.read` to return items with keys `ars:a` and `tc:b`; calls `sources.items(["2026-12-22 ai ars:a"])`; asserts only `tc:b` remains. Proves spec behaviour 15.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_items_with_empty_made_keeps_everything`: same fixture, `sources.items([])`, asserts both items remain. Proves spec behaviour 16.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_facts_returns_sources_and_sections_and_names_left_feed_items`: monkeypatches `sources.read` to omit `ars:gone`, calls `sources.facts({"keys": ["ars:gone"]})`, asserts `"sources"` and `"sections"` are present and `facts["left"] == ["ars:gone"]`. Proves spec behaviour 17.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_without_model_uses_ars_ninety_words_newest_first_and_caps_at_eight`: builds 10 Ars items with 90/89-word text and different `when` values, calls `sources.arrange([], items, [])`, asserts exactly 8 returned, all have 90+ words, and order is newest first. Proves spec behaviour 18.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_arrange_after_ai_moves_the_first_other_story_to_the_top`: passes `stories=[{"key": "ars:ai", "ai": True}, {"key": "ars:other", "ai": False}]`, `made=["2026-12-22 ai ars:old"]`, and asserts `sources.arrange(...)[0]["key"] == "ars:other"`. Proves spec behaviour 19.
- [ ] `shows/tech-daily/tests/test_safe_mode_sources.py`, `test_mark_writes_day_kind_and_keys`: asserts `sources.mark({"key": "ars:a", "ai": True}, {}, "2026-12-22") == "2026-12-22 ai ars:a"` and the same with `ai=False` returns `"2026-12-22 other ars:a"`. Proves spec behaviour 20.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_topics_prompt_is_word_for_word`: compares `prompts.topics(fixture_items)` to the exact old literal copied from `safemode/topics.py` at the approved tag. Proves spec behaviour 21.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_script_prompt_is_word_for_word`: compares `prompts.script(fixture_facts, "en", "pilot")` to the exact old literal copied from `safemode/llm.py` at the approved tag. Proves spec behaviour 21.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_issue_opening_is_word_for_word`: asserts `prompts.OPENING == prompts.ISSUE_OPENING == <exact old opening literal>`. Proves spec behaviour 21.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_topics_prompt_with_no_items_still_returns_the_prompt`: calls `prompts.topics([])` and asserts it equals the same full prompt literal, with no exception. Proves spec behaviour 22.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_cards_hook_borrowed_and_describe`: asserts `checks.HOOK == 40`, `checks.CARDS` equals the old card schema shape, `checks.BORROWED` equals the old value, and `checks.describe(old_card, "en")` returns the old description. Proves spec behaviour 23.
- [ ] `shows/tech-daily/tests/test_safe_mode_script.py`, `test_a_capitalised_hook_is_rejected`: builds the old minimal script/facts fixture with an all-capitals hook and asserts `checks.problems(...)` returns the old “capital” message and no other change. Proves spec behaviour 23.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The stage, and the old code goes
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/stage.py, shows/tech-daily/look.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/README.md, docs/safe-mode.md, sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md, shows/tech-daily/safemode/**, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_episode.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_mail.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: docs/safe-mode/pilot/**, shows/tech-daily/episodes/2026-12-22-pilot/**, shows/tech-daily/episodes/2026-12-22-rocket-caught-by-chopsticks/**, shows/tech-daily/episodes/2026-12-22-strava-s-80-recap-paywall/** -->

**Goal:** Safe Mode’s stage and look run on `vdlc_shows.timing` and `host_sheet`, the by-hand comparison is recorded, and the old `safemode/` package, requirements and superseded tests are gone.

**Changes:**
- `shows/tech-daily/stage.py`: copy `shows/tech-daily/safemode/stage.py` to this top-level module. Replace every local timing import with `from vdlc_shows import timing`; import the look module with `from . import look`. Keep all existing public names, including:
  ```python
  class Show:
      def __init__(self, script: dict) -> None
      def frame(self, t: float) -> Image.Image
      def stills(self) -> list[Image.Image]
  ```
  Replace uses of `safemode.timing.FPS`, `LEAD`, `WALK_OFF`, `END_CARD`, `timeline`, `tokens`, `speech_seconds`, `beat_seconds` with `timing.*`.
- `shows/tech-daily/look.py`: copy `shows/tech-daily/safemode/look.py` to this top-level module. Keep `font`, `fit`, `wrap`, `fit_lines`, `Pen`, `norbert` and all helpers. Keep:
  ```python
  def host_sheet() -> Image.Image
  ```
  It must return an image showing every mood used by Safe Mode’s host sheet.
- `shows/tech-daily/tests/test_safe_mode_stage.py`: move and adapt the existing stage tests. Import `stage` and `look` as top-level modules. Keep the old frame/stills/card assertions, and add a test that `stage.timing is vdlc_shows.timing`.
- `shows/tech-daily/tests/test_safe_mode_show.py`: create the new integration/deletion test file. Include assertions that `look.host_sheet()` returns a non-empty `PIL.Image.Image`, that the pilot script still draws, and that no old package/requirements/tests remain.
- `shows/tech-daily/README.md`: keep the public Safe Mode description. Remove every instruction that mentions `shows/tech-daily/safemode/` or the old requirements files. Add the engine install/test commands:
  ```bash
  bash shows/tech-daily/install.sh uv pip install ruff==0.17.8
  python -m pytest shows/tech-daily/tests -v
  ```
- `docs/safe-mode.md`: add one line at the top, `> This document describes the first build of Safe Mode.` Leave every existing word after that line unchanged.
- `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md`: create with:
  ```markdown
  # Build log — Piece 6 Safe Mode uses the engine

  ## Once-only comparison

  - 300 topics issues, prompts, fact sheets and markers: match.
  - 3,000 good and bad scripts: same verdict.
  - Every twelfth frame of three episodes and both committed Safe Mode episode PDFs: match pixel for pixel.
  - Intended differences: a no-model list stops at 8 stories; Norbert’s name is no longer among the names to read; the end card is one line in `script.md`; scripts say `"lang": "en"`.
  ```
- Delete `shows/tech-daily/safemode/**`, `shows/tech-daily/requirements.in`, `shows/tech-daily/requirements.txt`, and the superseded tests: `test_safe_mode_book.py`, `test_safe_mode_cli.py`, `test_safe_mode_episode.py`, `test_safe_mode_feeds.py`, `test_safe_mode_mail.py`, `test_safe_mode_numbers.py`, `test_safe_mode_topics.py`, `test_safe_mode_voice.py`, `test_safe_mode_write.py`.
- Do not create a corpus or fixture folder. Keep the moved tests in `test_safe_mode_sources.py`, `test_safe_mode_script.py`, `test_safe_mode_stage.py` and `test_safe_mode_show.py`.

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_stage_uses_vdlc_shows_timing`: imports `stage` and `from vdlc_shows import timing`; asserts `stage.timing is timing`. Proves the timing half of spec behaviour 24.
- [ ] `shows/tech-daily/tests/test_safe_mode_stage.py`, `test_show_frame_and_stills_draw_the_pilot`: loads `shows/tech-daily/episodes/2026-12-22-pilot/script.json`, creates `show = stage.Show(script)`, asserts `isinstance(show.frame(0.0), Image.Image)`, asserts `show.frame(0.0).size == show.frame(1.0).size`, and asserts `isinstance(show.stills(), list)` with at least one image. Proves stage behavior in spec behaviour 24.
- [ ] `shows/tech-daily/tests/test_safe_mode_show.py`, `test_host_sheet_shows_every_mood`: calls `look.host_sheet()`, asserts `isinstance(image, Image.Image)`, asserts width and height are positive, and asserts the image is not a single flat color by checking at least two distinct pixel colors. Proves the `host_sheet` half of spec behaviour 24.
- [ ] `shows/tech-daily/tests/test_safe_mode_show.py`, `test_no_old_safe_mode_package_or_requirements`: asserts `not Path("shows/tech-daily/safemode").exists()`, `not Path("shows/tech-daily/requirements.in").exists()`, and `not Path("shows/tech-daily/requirements.txt").exists()`. Proves spec behaviours 13 and 25.
- [ ] `shows/tech-daily/tests/test_safe_mode_show.py`, `test_no_test_imports_safemode_or_keeps_a_corpus`: reads every `shows/tech-daily/tests/*.py` file and asserts no file contains `from safemode`, `import safemode` or `safemode.`; asserts `not Path("shows/tech-daily/tests/fixtures").exists()` and `not Path("shows/tech-daily/tests/corpus").exists()`. Proves spec behaviours 25 and 26.
- [ ] `shows/tech-daily/tests/test_safe_mode_show.py`, `test_build_log_records_comparison_and_intended_differences`: reads `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md` and asserts it contains `300`, `3,000`, `every twelfth frame`, `both committed Safe Mode episode PDFs`, `8 stories`, `Norbert`, `one line`, and `"lang": "en"`. Proves spec behaviours 27 and 28; the comparison itself is the phase review gate.
- [ ] `shows/tech-daily/tests/test_safe_mode_show.py`, `test_readme_and_docs_describe_the_first_build`: reads `shows/tech-daily/README.md` and asserts it does not contain `safemode/` and does contain `install.sh`; reads `docs/safe-mode.md` and asserts its first line contains `first build of Safe Mode`. Proves spec behaviour 29.
- [ ] The phase-1 and phase-2 tests still pass unchanged after deletion, and the full remaining Safe Mode test directory passes. Proves spec behaviour 30 for this feature’s tests.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests -v
test ! -e shows/tech-daily/safemode
test ! -e shows/tech-daily/requirements.in
test ! -e shows/tech-daily/requirements.txt
test -z "$(grep -R -E 'from safemode|import safemode|safemode\.' shows/tech-daily || true)"
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- The copied `if:` or `concurrency:` is subtly changed: Phase 1’s approved-tag comparison test catches it.
- `install.sh` fetches the wrong commit or fails offline in a test: Phase 1’s fake-`git` test proves commit extraction and installer invocation without network; the final job’s setup uses the real install.
- `show.toml` keys differ from the engine template: Phase 2 parses the file and Phase 3 exercises the pilot; if the engine template disagrees, use the template keys and update the phase-2 TOML test.
- Prompt text drifts during the move: Phase 2’s word-for-word tests compare against literals copied from the approved-tag old files.
- `arrange` AI detection is ambiguous: Phase 2 pins the assumed `story["ai"]` flag and marker check; a reviewer must confirm this matches the engine contract before phase 3.
- Deleting `safemode/` breaks a forgotten import: Phase 3’s grep check and the full `shows/tech-daily/tests` run catch it.
- The pixel comparison cannot be re-run by an automated test from this repository alone: Phase 3 records the result and the review gate checks the build log; no test keeps a corpus or old package.

## Open questions
- The two watched evenings do not name who watches them. Assumed the owner watches the scheduled runs and accepts them before Piece 7; this is manual and not covered by an automated phase.
- “Both committed PDFs” is assumed to mean the two Safe Mode episode PDFs under `shows/tech-daily/episodes/2026-12-22-rocket-caught-by-chopsticks/` and `shows/tech-daily/episodes/2026-12-22-strava-s-80-recap-paywall/`, not every PDF in the repository.
- The show README wording is not specified. Assumed it keeps the same public description and only replaces instructions for the removed `safemode/` package with `install.sh` and the test command.
- The exact `show.toml` key names are not shown in Facts. Assumed `name`, `host`, `slug`, `language`, `seconds`, `min_words`, `voice`, `[aloud].spelled`, `[aloud].said`, `[book.en].sources`, `[book.en].original`, `[book.en].notes`; if `.vdlc-engine/templates/show.toml` differs, use the template’s names and keep the same values.
- The spec says “English” but the engine language code and intended script output are `en`. Assumed `language = "en"` with `[book.en]`.
- The exact return shape of `facts(topic)` beyond `sources` and `sections` is not shown. Assumed an additional `"left"` list of topic keys no longer in the feeds.
- The export name for the issue opening is not shown. Assumed `OPENING` with alias `ISSUE_OPENING`.
- The `arrange` “AI episode” signal is not shown. Assumed `topic`/`story` dicts use an `ai` boolean, and previous markers contain `" ai "` when padded with spaces.
- The location of `build-log.md` is assumed to be `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md`.
- The approved piece-6 phase-target list omits `build-log.md`, but intent requires it. It is added to Phase 3’s targets rather than shrinking the “Done when” item.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/012-vdlc-shows-piece-6-safe-mode`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

