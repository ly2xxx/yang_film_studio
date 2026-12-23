<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-6@2346bca -->
## Approach
Make `.github/workflows/safe-mode.yml` a thin pinned caller, add `install.sh` and root `tests/conftest.py`, then move Safe Mode’s settings, feeds, sources, prompts, checks, stage and look into the show’s engine-facing files, comparing against the approved-tag code before deleting `safemode/` and the old dependency/test files.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `.github/workflows/safe-mode.yml` is the short caller from the engine’s `templates/show.yml` at commit `0327e7c7109b6de179155ee6084d97dfe882e709`: 18:17 UTC, the existing `issue`, `pick`, `note` form, the same who-may-pick and concurrency rules, one `show` job with `show: shows/tech-daily`, each secret passed only by name, and nothing a person or the model writes inside a `run:`. `shows/tech-daily/install.sh` reads that commit from the workflow, installs the engine into `.vdlc-engine` with the command it is given, and is used by `safe-mode-tests.yml`; `tests/conftest.py` puts `.vdlc-engine` on `sys.path` or says to run `install.sh`. | 1–9 | Phase 1 |
| `show.toml` and `sources.py`, `prompts.py`, `checks.py`, `stage.py` and `look.py` give the engine Safe Mode’s exact settings and behavior: Norbert, `safe-mode`, English, 120 to 185 seconds, `min_words` 90, voice `bm_daniel`, `[aloud]` from `SPELLED` and `SAID`, and `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`; feeds with `read(now=None)` and warnings through `report.warning`; `items` leaving out made stories, `facts` naming what has left the feeds, `arrange` without the model using Ars Technica items with 90 words newest first and moving the first other story to the top after an AI episode, and `mark` writing `<day> ai\|other <keys>`; both prompts and the issue opening word for word; the cards, `HOOK` 40, `BORROWED`, no hook in capitals and `describe`; timing from `vdlc_shows.timing` and `host_sheet`. | 10–25 (Phase 2); 26–27 (Phase 3) | Phase 2 / Phase 3 |
| Before the old code is deleted, the comparison holds: 300 topics issues, prompts, fact sheets and markers match; 3,000 good and bad scripts get the same verdict; every twelfth frame of three episodes and both committed PDFs match pixel for pixel; only the intended differences remain (the no-model list stops at 8 stories, Norbert’s name is no longer among the names to read, the end card is one line in `script.md`, and scripts say `"lang": "en"`); then `safemode/`, `requirements.in`, `requirements.txt` and the tests of code now owned by the engine are deleted, the moved functions keep their tests, and the show README and `docs/safe-mode.md` are updated. | 28–33 | Phase 3 |
| Two scheduled evenings of Safe Mode are watched before Piece 7 begins. | — | NOT COVERED |
| The existing tests still pass. | 34 | Phase 3 / final verification |

## Phase 1: The thin caller and engine install
<!-- phase: 1 -->
<!-- targets: .github/workflows/safe-mode.yml, .github/workflows/safe-mode-tests.yml, shows/tech-daily/install.sh, tests/conftest.py, shows/tech-daily/tests/test_safe_mode_daily.py -->
<!-- frozen: .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/vdlc-book.yml, .github/workflows/bounce-back.yml, .github/workflows/bounce-back-tests.yml, shows/sports-daily/**, films/**, cards/**, docs/vdlc-shows.md -->

**Goal:** Safe Mode’s workflow is a single pinned reusable-workflow call, and the repo can install and import the engine from `.vdlc-engine`.

**Changes:**
- `.github/workflows/safe-mode.yml`: keep the approved tag’s `on.workflow_dispatch.inputs` for `issue`, `pick`, `note`, its who-may-pick `if:` expression, its `permissions`, and its `concurrency`. Ensure the schedule contains `17 18 * * *`; preserve any existing `17 6 * * *` entry from the approved workflow. Replace `jobs` with exactly:
  ```yaml
  jobs:
    show:
      uses: ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709
      with:
        show: shows/tech-daily
      secrets:
        OLLAMA_API_KEY: ${{ secrets.OLLAMA_API_KEY }}
        MAIL_USERNAME: ${{ secrets.MAIL_USERNAME }}
        MAIL_PASSWORD: ${{ secrets.MAIL_PASSWORD }}
        MAIL_TO: ${{ secrets.MAIL_TO }}
        MAIL_SERVER: ${{ secrets.MAIL_SERVER }}
  ```
  There must be no `run:` key anywhere in this file.
- `.github/workflows/safe-mode-tests.yml`: keep `actions/checkout`, `actions/setup-python`, the apt install of `ffmpeg fonts-dejavu-core`, and the final `python -m pytest -q shows/tech-daily/tests`. Replace the direct `pip install -q -r shows/tech-daily/requirements.txt pytest` step with:
  ```yaml
      - run: |
          sudo apt-get update -qq
          sudo apt-get install -y -qq ffmpeg fonts-dejavu-core > /dev/null
          bash shows/tech-daily/install.sh pip install pytest
  ```
- `shows/tech-daily/install.sh`: replace the current script with:
  ```bash
  #!/usr/bin/env bash
  set -euo pipefail
  cd "$(dirname "$0")/../.."

  workflow=".github/workflows/safe-mode.yml"
  commit="$(sed -n 's#.*ly2xxx/\.vdlc-shows/\.github/workflows/vdlc-github-show\.yml@\([0-9a-f]\{40\}\).*#\1#p' "$workflow" | head -n 1)"
  if [ -z "$commit" ]; then
    echo "No engine commit found in $workflow" >&2
    exit 1
  fi

  if [ ! -d .vdlc-engine/.git ]; then
    git clone --quiet https://github.com/ly2xxx/.vdlc-shows.git .vdlc-engine
  fi
  git -C .vdlc-engine fetch --quiet origin "$commit"
  git -C .vdlc-engine checkout --quiet "$commit"

  "$@" -r .vdlc-engine/requirements.txt
  if [ -f shows/tech-daily/requirements.txt ]; then
    "$@" -r shows/tech-daily/requirements.txt
  fi
  ```
  The legacy `shows/tech-daily/requirements.txt` block is transitional until Phase 3 deletes that file.
- `tests/conftest.py`: create at repository root:
  ```python
  import sys
  from pathlib import Path

  ROOT = Path(__file__).resolve().parents[1]
  ENGINE = ROOT / ".vdlc-engine"
  if not ENGINE.is_dir():
      raise RuntimeError(
          "Missing .vdlc-engine; run: bash shows/tech-daily/install.sh uv pip install ruff==0.17.8"
      )
  engine = str(ENGINE)
  if engine not in sys.path:
      sys.path.insert(0, engine)
  ```

**Definition of done:**
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_workflow_is_pinned_thin_caller`: loads `.github/workflows/safe-mode.yml` with `yaml.safe_load`; asserts `list(data["jobs"]) == ["show"]`, `data["jobs"]["show"]["uses"] == "ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709"`, `data["jobs"]["show"]["with"] == {"show": "shows/tech-daily"}`, and the five secret keys map to `${{ secrets.<name> }}` exactly.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_workflow_keeps_approved_dispatch_schedule_concurrency_and_who`: reads the approved workflow with `git show sdlc/012-vdlc-shows-piece-6-safe-mode/approved:.github/workflows/safe-mode.yml`, loads both YAML files with `yaml.safe_load`, and asserts `workflow_dispatch.inputs`, `concurrency`, `permissions`, and any job-level who-may-pick `if:` are equal to the approved values; asserts at least one schedule cron equals `17 18 * * *`.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_workflow_has_no_run_blocks_or_input_interpolation`: recursively walks the parsed YAML and asserts no dict key is `run` and no string contains `${{ inputs.`.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_install_script_reads_commit_and_installs_engine`: uses `tmp_path`; creates `shows/tech-daily/install.sh` from the repo file, `.github/workflows/safe-mode.yml` with the pinned `uses:` line, `bin/git` and `bin/installer` fake executables; runs `bash shows/tech-daily/install.sh installer` with `PATH` containing `bin` and `GIT_LOG` pointing at a log file; fake `git clone` creates `.vdlc-engine/.git`; asserts the git log contains `fetch --quiet origin 0327e7c7109b6de179155ee6084d97dfe882e709` and `checkout --quiet 0327e7c7109b6de179155ee6084d97dfe882e709`, and the installer log starts with `-r .vdlc-engine/requirements.txt`. No real network is used; no background process remains.
- [ ] `shows/tech-daily/tests/test_safe_mode_daily.py`, `test_conftest_fails_without_engine_and_adds_existing_engine`: copies `tests/conftest.py` into a temporary `tests/` folder; with no `.vdlc-engine`, runs `python tests/conftest.py` and asserts non-zero exit plus `install.sh` in stdout or stderr; with an empty `.vdlc-engine/` folder, runs `python -c "import runpy; runpy.run_path('tests/conftest.py'); import sys; print(any(p.endswith('.vdlc-engine') for p in sys.path))"` and asserts stdout contains `True`.
- [ ] `bash shows/tech-daily/install.sh uv pip install ruff==0.17.8` succeeds from the repository root and leaves `.vdlc-engine` importable.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_daily.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: Settings, news, prompts and checks
<!-- phase: 2 -->
<!-- targets: shows/tech-daily/show.toml, shows/tech-daily/voice.py, shows/tech-daily/book.py, shows/tech-daily/feeds.py, shows/tech-daily/sources.py, shows/tech-daily/prompts.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/tech-daily/tests/fixtures/** -->
<!-- frozen: .github/workflows/**, shows/tech-daily/safemode/**, shows/tech-daily/stage.py, shows/tech-daily/look.py, shows/tech-daily/install.sh, tests/conftest.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_stage.py, shows/sports-daily/**, films/**, cards/** -->

**Goal:** `settings.load("shows/tech-daily")` exposes Safe Mode’s real settings, and the new show modules reproduce Safe Mode’s feeds, selection, prompts and checks.

**Changes:**
- `shows/tech-daily/show.toml`: copy the key layout of `.vdlc-engine/templates/show.toml` at the pinned commit. Fill it with: show name `Safe Mode`; host `Norbert`; slug `safe-mode`; language `en`; duration 120 to 185 seconds; `min_words = 90`; voice `bm_daniel`; `[aloud]` referencing `SPELLED` and `SAID` from `voice.py`; `[book.en]` referencing `SOURCES`, `ORIGINAL` and `NOTES` from `book.py`. Do not invent key names: use the template’s names exactly.
- `shows/tech-daily/voice.py`: copy `SPELLED` and `SAID` verbatim from `shows/tech-daily/safemode/voice.py`; no other code.
- `shows/tech-daily/book.py`: copy `SOURCES`, `ORIGINAL` and `NOTES` verbatim from `shows/tech-daily/safemode/book.py`; no other code.
- `shows/tech-daily/feeds.py`: move `safemode/feeds.py` here. Keep the existing `get`, `_Paragraphs`, `_paragraphs`, `_last_part`, `_utc`, `_item`, `_rss`, `_ars`, `_techcrunch`, `_hacker_news` helpers. Use `from vdlc_shows import report`. Keep `def read(fetch=get, now: dt.datetime | None = None) -> list[dict]:`. In the per-feed loop, catch `Exception as exc`, call `report.warning("Feed failed", f"{exc}")`, and continue. Skip any RSS item with no title, link or readable date. An empty body returns `[]` without raising.
- `shows/tech-daily/sources.py`: add `from . import feeds` and `from vdlc_shows import topics as _topics` only if needed. Export:
  - `def items(made: list[str]) -> list[dict]`: parse each marker with `parts = marker.split(maxsplit=2)`; if `len(parts) == 3`, collect `parts[2].split()` as made keys; return `[item for item in feeds.read() if item["key"] not in made_keys]`.
  - `def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]`: move the old Safe Mode ordering code. Without a model result, keep Ars Technica stories with at least 90 words newest first, then the rest. If any `made` marker has second token `"ai"`, move the first non-AI story to index 0.
  - `def facts(topic: dict) -> dict`: move the old `collect` body; return a dict containing at least `"sources"` and `"sections"`, and a `"missing"` list naming feed items no longer present.
  - `def mark(topic: dict, facts: dict, day: str) -> str`: move the old marker code; return `"<day> ai <keys>"` for an AI topic and `"<day> other <keys>"` otherwise.
- `shows/tech-daily/prompts.py`: move the old topics prompt and script prompt bodies into `def topics(items: list[dict]) -> str` and `def script(facts: dict, language: str, source) -> str`. Keep the issue opening word for word. Use only `vdlc_shows` imports and local data.
- `shows/tech-daily/checks.py`: move the old card table and script checker into `CARDS`, `HOOK = 40`, `BORROWED`, `def problems(script: dict, facts: dict, language: str) -> list[str]`, and `def describe(card: dict, language: str) -> str`. Keep the old all-capitals hook rejection; it must add a problem when the hook has letters and equals its own uppercase form.
- `shows/tech-daily/tests/fixtures/**`: copy the approved-tag fixtures needed by the tests: one topic/item list, the exact old topics prompt text, the exact old script prompt text, one shape-right script, one capital-hook copy of that script, and one card. Do not generate new expected text by rewriting prompts.
- `shows/tech-daily/tests/test_safe_mode_sources.py`: add tests:
  - `test_items_omits_made_story`: monkeypatches `sources.feeds.read` to return `[{"key": "ars:some-story"}, {"key": "ars:other"}]`, calls `sources.items(["2026-12-22 ai ars:some-story"])`, asserts only `ars:other` remains.
  - `test_items_returns_all_when_made_empty`: same inputs with `[]`, asserts both keys.
  - `test_feeds_empty_returns_empty` and `test_feed_failure_warns_and_continues`: monkeypatch `feeds._ars`, `feeds._techcrunch`, `feeds._hacker_news` and `vdlc_shows.report.warning`; one raises, the others return fixture items; assert one warning call and the other items returned.
  - `test_arrange_keeps_ars_technica_90_words_newest_first`: constructs stories with source `Ars Technica`, 90+ words and descending dates; asserts the order.
  - `test_arrange_moves_first_other_after_ai`: `made` contains an `ai` marker and a non-AI story; asserts that story is at index 0.
  - `test_facts_has_sources_sections_and_missing`: calls `sources.facts` on the fixture topic and asserts the three keys are present.
  - `test_mark_ai_and_other`: asserts exact `<day> ai <keys>` and `<day> other <keys>` strings.
- `shows/tech-daily/tests/test_safe_mode_script.py`: add tests:
  - `test_topics_prompt_matches_approved_fixture` and `test_script_prompt_matches_approved_fixture`: assert equality with the copied fixture text.
  - `test_cards_hook_and_borrowed`: asserts `checks.HOOK == 40`, `hasattr(checks, "BORROWED")`, `isinstance(checks.CARDS, dict)`.
  - `test_capital_hook_is_a_problem`: loads the capital-hook script fixture and asserts `checks.problems(script, facts, "en")` is non-empty.
  - `test_describe_matches_approved_fixture`: asserts `checks.describe(card, "en")` equals the fixture text.

**Definition of done:**
- [ ] `settings.load("shows/tech-daily")` succeeds with `.vdlc-engine` on `sys.path`, and the raw `show.toml` contains the required Safe Mode values and no other show name.
- [ ] The new test files above pass and cover the exact prompt/check fixtures copied from the approved tag.
- [ ] `rg -n "safemode|sports-daily" shows/tech-daily/show.toml shows/tech-daily/{feeds,sources,prompts,checks,voice,book}.py` prints nothing.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_sources.py shows/tech-daily/tests/test_safe_mode_script.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: Stage, look, comparison and deletion
<!-- phase: 3 -->
<!-- targets: shows/tech-daily/stage.py, shows/tech-daily/look.py, shows/tech-daily/install.sh, shows/tech-daily/tests/test_safe_mode_stage.py, shows/tech-daily/tests/test_safe_mode_show.py, shows/tech-daily/tests/old_safemode.py, shows/tech-daily/README.md, docs/safe-mode.md, shows/tech-daily/safemode/**, shows/tech-daily/requirements.in, shows/tech-daily/requirements.txt, shows/tech-daily/tests/test_safe_mode_book.py, shows/tech-daily/tests/test_safe_mode_cli.py, shows/tech-daily/tests/test_safe_mode_episode.py, shows/tech-daily/tests/test_safe_mode_feeds.py, shows/tech-daily/tests/test_safe_mode_mail.py, shows/tech-daily/tests/test_safe_mode_numbers.py, shows/tech-daily/tests/test_safe_mode_topics.py, shows/tech-daily/tests/test_safe_mode_voice.py, shows/tech-daily/tests/test_safe_mode_write.py -->
<!-- frozen: .github/workflows/**, tests/conftest.py, shows/tech-daily/show.toml, shows/tech-daily/voice.py, shows/tech-daily/book.py, shows/tech-daily/feeds.py, shows/tech-daily/sources.py, shows/tech-daily/prompts.py, shows/tech-daily/checks.py, shows/tech-daily/tests/test_safe_mode_daily.py, shows/tech-daily/tests/test_safe_mode_sources.py, shows/tech-daily/tests/test_safe_mode_script.py, shows/sports-daily/**, films/**, cards/** -->

**Goal:** The show renders through the engine’s timing, old Safe Mode code is gone, and the remaining show tests prove the move with comparison fixtures.

**Changes:**
- `shows/tech-daily/stage.py`: move `safemode/stage.py` here. Replace `from safemode import timing` with `from vdlc_shows import timing` and `from safemode import look` with `from . import look`. Keep exact exported signatures: `background(lights: str = "", t: float = 0.0, laughing: float = 0.0) -> Image.Image`, `card(img: Image.Image, card: dict) -> None`, `hook_band(img: Image.Image, text: str) -> None`, and `class Show` with `__init__(self, script: dict)`, `frame(self, t: float) -> Image.Image`, `stills(self) -> list[Image.Image]`. Do not rewrite drawing code.
- `shows/tech-daily/look.py`: move `safemode/look.py` here unchanged except it must not import `safemode`; keep `def host_sheet() -> Image.Image` and all drawing helpers.
- `shows/tech-daily/install.sh`: remove the transitional `if [ -f shows/tech-daily/requirements.txt ]` block; leave the engine install and `"$@" -r .vdlc-engine/requirements.txt` only.
- `shows/tech-daily/tests/old_safemode.py`: add a helper that reads the approved tag with `git ls-tree -r --name-only sdlc/012-vdlc-shows-piece-6-safe-mode/approved shows/tech-daily/safemode` and `git show <tag>:<path>`, writes the old package into a `tmp_path / "safemode"` folder, prepends `tmp_path` to `sys.path`, imports `safemode`, and returns the package. No network.
- `shows/tech-daily/tests/test_safe_mode_stage.py`: replace old imports with `from vdlc_shows import settings` and `show = settings.load("shows/tech-daily"); stage = show.module("stage")`. Add `test_every_twelfth_frame_matches_approved_renderer` parametrized over `shows/tech-daily/episodes/2026-12-22-pilot`, `2026-12-22-rocket-caught-by-chopsticks`, `2026-12-22-strava-s-80-recap-paywall`. Load each `script.json`, build old `safemode.stage.Show` from the approved tag and new `stage.Show`; for frame indices `i % 12 == 0` up to the last row’s end, call both `frame(i / timing.FPS)` and assert `ImageChops.difference(a, b).getbbox() is None`.
- `shows/tech-daily/tests/test_safe_mode_show.py`: add:
  - `test_background_and_host_sheet_match_approved`: compare `stage.background()` and `look.host_sheet()` against the approved-tag `safemode` versions pixel for pixel.
  - `test_old_package_and_requirements_are_gone`: asserts `not Path("shows/tech-daily/safemode").exists()`, `not Path("shows/tech-daily/requirements.in").exists()`, `not Path("shows/tech-daily/requirements.txt").exists()`, and the nine old test paths from the target list do not exist.
  - `test_show_files_do_not_name_safemode_or_other_show`: walks `shows/tech-daily/**/*.py` and `show.toml`, asserts no text contains `safemode`, `sports-daily`, or `Bounce Back`.
  - `test_docs_describe_engine_and_install`: reads `shows/tech-daily/README.md` and `docs/safe-mode.md`, asserts both contain `install.sh` and neither contains `safemode/`.
  - `test_committed_pdfs_are_unchanged`: asserts the two pilot episode PDFs under `shows/tech-daily/episodes/` are byte-identical to the approved tag via `git show`; the rebuilt-PDF pixel check is recorded as a manual review-gate check when the engine API is not exposed in this repo.
- `shows/tech-daily/README.md` and `docs/safe-mode.md`: replace instructions for the deleted `safemode/` package with the `install.sh` + pinned-engine flow; keep the existing public description of hours, labels, `/pick`, branch names, markers, episode folders, file names, script-book look, secrets and variables unchanged.
- Delete `shows/tech-daily/safemode/**`, `shows/tech-daily/requirements.in`, `shows/tech-daily/requirements.txt`, and the nine old test files listed in the target line.

**Definition of done:**
- [ ] `test_every_twelfth_frame_matches_approved_renderer` passes for the three committed Safe Mode episodes.
- [ ] `test_background_and_host_sheet_match_approved` passes against the approved-tag renderer.
- [ ] `test_old_package_and_requirements_are_gone` passes, proving the old package and old dependency/test files are absent.
- [ ] `test_show_files_do_not_name_safemode_or_other_show` passes, proving the show files use only local modules and `vdlc_shows`.
- [ ] `test_docs_describe_engine_and_install` passes, proving the docs describe the new flow.
- [ ] The remaining show tests import and pass with only `.vdlc-engine` and `vdlc_shows` available.

**Verify:**
```bash
python -m pytest shows/tech-daily/tests/test_safe_mode_stage.py shows/tech-daily/tests/test_safe_mode_show.py -v
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks
- YAML parses the key `on` as boolean `True`; Phase 1 tests must use `data.get("on") or data.get(True)` and would catch a broken trigger shape.
- `install.sh` test could accidentally clone the real engine; Phase 1 uses a fake `git` on `PATH` and a log file, so the test is offline and catches bad commit extraction.
- `show.toml` key names are taken from the pinned engine template; Phase 2’s `settings.load` test catches a wrong layout or missing value.
- Prompt and check text could drift while moving; Phase 2 compares against approved-tag fixtures copied before deletion.
- Stage pixels can differ because of fonts or timing imports; Phase 3 compares every twelfth frame against the approved-tag `safemode.stage` renderer and catches a wrong `vdlc_shows.timing` import.
- Deleting `safemode/` can break hidden imports; Phase 3’s no-name test and full-suite final verification catch leftover `import safemode` or `sys.path` use.
- The manual two-evening watch is not automated; if it slips, the final acceptance gate for Piece 7 is not met even when the test suite passes.

## Open questions
- The exact `show.toml` key names and table layout are not shown in the facts. The plan assumes the pinned engine’s `templates/show.toml` layout and fills only the values listed in the spec; Phase 2’s `settings.load` test is the guard.
- `voice.py` and `book.py` are named by the spec but not in the piece-6 phase list. The plan assumes they belong at `shows/tech-daily/voice.py` and `shows/tech-daily/book.py` so `show.toml` can reference their constants after deletion.
- The exact who-may-pick and concurrency clauses are copied from the approved tag rather than restated here. The approved tag is the source of truth.
- The 06:17 UTC trigger is not in Piece 6’s main clause; the plan preserves it if it already exists in the approved workflow and asserts the required 18:17 entry.
- The 300 topics-issue fixtures and 3,000-script corpus are not visible in the repository listing. The plan assumes they are already in the old test data or supplied at the review gate; if absent, only the smaller approved fixtures can be compared.
- The rebuilt-PDF pixel comparison needs the engine’s book-building API, which is not shown in the facts. The automated test only asserts the committed PDFs are unchanged; the actual rebuild comparison is a manual review-gate check.
- The “two scheduled evenings” watch is not delivered by any code phase. It is an owner acceptance step and is marked NOT COVERED in the Coverage table.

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

