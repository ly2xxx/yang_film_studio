<!-- sdlc stage=plan model=deepseek-v4.1-flash:cloud from=intent.md,spec.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-7@f048b53 -->
## Approach
Point Bounce Back at the pinned engine the way Safe Mode already is, and rebuild `shows/sports-daily/` as the show-local half of that engine call: first the short workflow, `install.sh` and the test wiring; then `show.toml`, `sources.py`, `prompts.py` and `checks.py` moved out of `tools/` with only the named episode keys reshaped; then `stage.py` and `look.py` moved the same way, `tools/` and its requirements files deleted, and the hand comparison written into `build-log.md`. Nothing is rewritten from scratch: every function moves from the file it lives in today, every remaining difference is one the design names, and each phase proves itself with `python -m pytest` against real files in the repository.

## Coverage

| Done when (intent.md) | Spec behaviours | Phase |
| :-- | :-- | :-- |
| `.github/workflows/bounce-back.yml` is the short call at 06:17 UTC with today's form (language All/English/Chinese with All first; issue, pick, note), who may pick, concurrency, one job `show` whose `with` carries `show: shows/sports-daily` and the form's four values, each secret by name, and the engine's full commit. | 1, 2, 3, 4 | Phase 1 |
| `shows/sports-daily/` holds `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `look.py` and `install.sh`, following Safe Mode's files of the same names; `install.sh` reads the commit from the workflow, puts the engine in `.vdlc-engine` and installs its packages, and `bounce-back-tests.yml` uses it, installs the fonts and no ffmpeg. | 5, 6, 7 (Phase 1); 9, 10, 12, 13, 15, 16, 17, 18 (Phase 2); 8 (Phase 3) | Phase 1, 2 and 3 |
| The five committed episodes pass the new checks: `script.json` calls `graphic` `card`, has no `games` in a segment, and has `lang` and `end_card`; `timing.json` calls `file` `voice_file`; no other line changes. | 19, 20, 21, 22 | Phase 2 |
| The intended differences hold: the script book has Safe Mode's layout with today's text and pictures; the video's sound is about -15 LUFS; a list made without the model stops at 8 stories; a Chinese set without `names` is refused. | 11, 14 (Phase 2); 23, 24 (Phase 3) | Phase 2 and 3 |
| A hand comparison, noted in `build-log.md`, matches the old code on topics issues, prompts, fact sheets, markers, 3,000 scripts' verdicts, the spoken words of every committed line, and every twelfth frame of the five episodes; no test keeps the old code, a corpus or a fixture folder. | 25, 26, 27 | Phase 3 |
| The existing tests still pass. | 28 | Phase 1, 2 and 3 (the final `python -m pytest -q`) |

## Phase 1: The call
<!-- phase: 1 -->
<!-- targets: .github/workflows/bounce-back.yml, .github/workflows/bounce-back-tests.yml, shows/sports-daily/install.sh, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: shows/tech-daily/**, .github/workflows/safe-mode.yml, .github/workflows/safe-mode-tests.yml, .github/workflows/sdlc.yml, .github/workflows/sdlc-phase.yml, .github/workflows/vdlc-book.yml, .github/workflows/dependabot-monitor.yml, .github/workflows/lint.yml, shows/sports-daily/requirements.txt, shows/sports-daily/requirements.in -->

**Goal:** `bounce-back.yml` is a one-job call to the engine at `0327e7c7109b6de179155ee6084d97dfe882e709` on the 06:17 UTC schedule, and `install.sh` puts that engine into `.vdlc-engine`.

**Changes:**

- `.github/workflows/bounce-back.yml`: replace the whole file with exactly this shape. Read the current file first and copy the **who-may-pick guard** (the `if:` key on the job, or the workflow-level `if:` if that is where it sits today) and the whole **`concurrency:` block** across verbatim — behaviour 4 keeps them unchanged, so their text is not invented here.

```yaml
name: Bounce Back

on:
  schedule:
    - cron: "17 6 * * *"
  workflow_dispatch:
    inputs:
      language:
        description: Language
        type: choice
        options:
          - All
          - English
          - Chinese
        default: All
      issue:
        description: Topics issue number
        type: string
        default: ""
      pick:
        description: Story to pick (1 is the first)
        type: string
        default: ""
      note:
        description: Note for the writer
        type: string
        default: ""

concurrency: <the current block, unchanged>

jobs:
  show:
    if: <the current guard, unchanged (omit the line if the guard is workflow-level)>
    uses: ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709
    with:
      show: shows/sports-daily
      language: ${{ inputs.language }}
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

  The job has no `steps:` and the file has no `run:` line.
- `.github/workflows/bounce-back-tests.yml`: keep its triggers, checkout, Python setup and pytest step; make exactly three changes: (a) in the `apt-get install` line replace the ffmpeg package with `fonts-dejavu-core fonts-liberation fonts-wqy-zenhei`, (b) replace the dependency install step with a step whose `run:` is `bash shows/sports-daily/install.sh uv pip install`, (c) leave everything else untouched. The file must not contain the word `ffmpeg` after the change.
- `shows/sports-daily/install.sh`: replace with this exact script (phase 3 deletes the last line, nothing else):

```bash
#!/usr/bin/env bash
# Put the engine this show names into .vdlc-engine, then install what the show needs.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$root"

workflow=".github/workflows/bounce-back.yml"
engine=".vdlc-engine"

commit="$(grep -m1 -oE '@[0-9a-f]{40}' "$workflow" || true)"
commit="${commit#@}"
if [ -z "$commit" ]; then
  echo "bounce-back.yml names no full 40-character engine commit" >&2
  exit 1
fi

if [ ! -d "$engine/.git" ]; then
  git init -q "$engine"
fi
git -C "$engine" remote add origin https://github.com/ly2xxx/.vdlc-shows >/dev/null 2>&1 || true
git -C "$engine" fetch -q --depth 1 origin "$commit"
git -C "$engine" -c advice.detachedHead=false checkout -q --force "$commit"

"$@" -r "$engine/requirements.txt"
"$@" -r shows/sports-daily/requirements.txt
```

- `shows/sports-daily/tests/conftest.py`: new file, the same shape as `shows/tech-daily/tests/conftest.py`:

```python
from __future__ import annotations

import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[3] / ".vdlc-engine"
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))
```

- `shows/sports-daily/tests/test_bounce_back_daily.py`: new file. Module-level helpers:

```python
import os
import re
import shutil
import subprocess
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "bounce-back.yml"
TESTS_WORKFLOW = ROOT / ".github" / "workflows" / "bounce-back-tests.yml"
COMMIT = "0327e7c7109b6de179155ee6084d97dfe882e709"
ENGINE = "ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@" + COMMIT


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def trigger(doc):
    # PyYAML reads an unquoted `on:` as the boolean True.
    return doc["on"] if "on" in doc else doc[True]


def prepare(tmp_path):
    """A throw-away repo holding a copy of install.sh, a fake git and a recorder on PATH."""
    script = tmp_path / "shows" / "sports-daily" / "install.sh"
    script.parent.mkdir(parents=True)
    shutil.copy(ROOT / "shows" / "sports-daily" / "install.sh", script)
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    git_log = tmp_path / "git.log"
    install_log = tmp_path / "install.log"
    (bin_dir / "git").write_text(
        "#!/usr/bin/env bash\n" f'printf "%s\\n" "$*" >> "{git_log}"\n' "exit 0\n",
        encoding="utf-8",
    )
    (bin_dir / "recorder").write_text(
        "#!/usr/bin/env bash\n" f'printf "%s\\n" "$*" >> "{install_log}"\n' "exit 0\n",
        encoding="utf-8",
    )
    (bin_dir / "git").chmod(0o755)
    (bin_dir / "recorder").chmod(0o755)
    return git_log, install_log


def run_install(tmp_path):
    env = dict(os.environ, PATH=f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    return subprocess.run(
        ["bash", "shows/sports-daily/install.sh", "recorder"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
```

- `shows/sports-daily/tests/test_flow.py`: delete the `workflow()` helper and every test that parses `.github/workflows/bounce-back.yml` or runs its steps with a stand-in `gh`; keep every other test and helper byte for byte. No new test goes into this file in this phase.

**Definition of done:**

- [ ] `shows/sports-daily/tests/test_bounce_back_daily.py`, test `test_the_workflow_is_the_short_call_to_the_engine`: proves behaviour 1. `list(doc["jobs"]) == ["show"]`; `doc["jobs"]["show"]["uses"] == ENGINE`; `trigger(doc)["schedule"] == [{"cron": "17 6 * * *"}]`; `"steps" not in doc["jobs"]["show"]`; `re.search(r"^\s*run\s*:", text, re.M) is None` on the raw text.
- [ ] same file, test `test_the_form_offers_all_three_languages_with_all_first`: behaviour 2. `set(inputs) == {"language", "issue", "pick", "note"}`; `inputs["language"] == {"description": ..., "type": "choice", "options": ["All", "English", "Chinese"], "default": "All"}` checked key by key (`options` compared as a list, order included); each of `issue`, `pick`, `note` has `type == "string"`.
- [ ] same file, test `test_the_job_passes_the_show_form_values_and_secrets_by_name`: behaviours 3. `show["with"]["show"] == "shows/sports-daily"`; for each of `language`, `issue`, `pick`, `note`, `f"inputs.{name}" in show["with"][name]`; `set(show["secrets"]) == {"OLLAMA_API_KEY", "MAIL_USERNAME", "MAIL_PASSWORD", "MAIL_TO", "MAIL_SERVER"}` and each value equals `f"${{{{ secrets.{name} }}}}"`.
- [ ] same file, test `test_the_job_keeps_its_guard_and_concurrency`: behaviour 4. `guard = doc["jobs"]["show"].get("if") or doc.get("if")`, `assert guard.strip()`; `concurrency = doc.get("concurrency") or doc["jobs"]["show"].get("concurrency")`, `assert concurrency["group"]`.
- [ ] same file, test `test_the_test_workflow_runs_install_and_the_fonts_without_ffmpeg`: behaviour 7. Gather every `step.get("run", "")` from `doc["jobs"][*]["steps"]`, assert one contains `bash shows/sports-daily/install.sh`; assert `"fonts-dejavu-core fonts-liberation fonts-wqy-zenhei" in text`; assert `"ffmpeg" not in text`.
- [ ] same file, test `test_install_reads_the_workflow_commit_and_fetches_it_into_the_engine_folder`: behaviour 5. `git_log, install_log = prepare(tmp_path)`; write `.github/workflows/bounce-back.yml` containing `uses: ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`; run; `assert done.returncode == 0, done.stderr`; `assert COMMIT in git_log.read_text() and ".vdlc-engine" in git_log.read_text()`; `assert "-r .vdlc-engine/requirements.txt" in install_log.read_text()`.
- [ ] same file, test `test_install_stops_when_the_workflow_names_no_full_commit`: behaviour 6. Same fixture with a workflow naming `@main`; `assert done.returncode != 0`; `assert not install_log.exists() or install_log.read_text() == ""`. Both install tests run under `tmp_path` only — no process, thread or server is left behind.
- [ ] `python -m pytest shows/sports-daily/tests/test_flow.py -v` passes with the old-workflow tests gone, and nothing else in that file changed.

**Verify:**

```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_daily.py -v
# tests/test_flow.py still exists in this phase and is deleted in phase 3
if [ -e shows/sports-daily/tests/test_flow.py ]; then python -m pytest shows/sports-daily/tests/test_flow.py -v; fi
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 2: The news and the words
<!-- phase: 2 -->
<!-- targets: shows/sports-daily/show.toml, shows/sports-daily/sources.py, shows/sports-daily/prompts.py, shows/sports-daily/checks.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/sports-daily/episodes/**, shows/sports-daily/tests/test_flow.py -->
<!-- frozen: .github/workflows/bounce-back.yml, .github/workflows/bounce-back-tests.yml, shows/sports-daily/install.sh, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/requirements.txt, shows/sports-daily/requirements.in, shows/tech-daily/** -->

**Goal:** `shows/sports-daily` now has its own settings, feeds, prompts and checks, and the five committed episodes are on the engine's JSON shape.

**Changes:**

- `shows/sports-daily/show.toml`: exactly these values, everything else moved verbatim:

```toml
name = "Bounce Back"
host = "Max"
prefix = "bounce-back"
languages = ["en", "zh"]
seconds = [120, 188]

[voices]
en = "am_puck"
zh = "zm_yunxi"

[aloud]
# every entry of the map in shows/sports-daily/tools/voice.py, verbatim

[book.en]
# every entry of TEXT in shows/sports-daily/tools/book.py for English, verbatim

[book.zh]
# every entry of TEXT in shows/sports-daily/tools/book.py for Chinese, verbatim
```

  Keys are strings, values strings; nothing is reworded.
- `shows/sports-daily/sources.py`: new module, no import of `tools/`. Move the bodies from `shows/sports-daily/tools/topics.py` (`sensitive`, `_ids`, `is_american`, `_team_names`, `_event_id`, `_merge_events`, `gather`, `world_first`, `suggest`, `language`, `_days_since`, `done_stories`, `is_done`, `made_days`, `still_to_make`, `markdown`, `read_topics`, `parse_pick`, `slug`) and the fetching helper from `tools/feed.py`, as `_get_json(url: str) -> object` with `gather(today: dt.date, fetch=_get_json, hours: int = 48) -> list[dict]`. Export exactly:

```python
def items(made: list[str]) -> list[dict]: ...          # one dict per well-formed marker, "key" = the marker payload
def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]: ...
def facts(topic: dict) -> dict: ...                    # {"sources": [...], "sections": [...]}
def mark(topic: dict, facts: dict, day: str) -> str: ...  # the `<!-- bounce-back-story ... -->` line
```

  `items` accepts `<path>:<event>`, `<path>:team:<id>`, `<path>:athlete:<id>`, `<path>:news:<id>` and drops anything else (empty id included). The dict shape beyond `"key"` follows `shows/tech-daily/sources.py:items`. `facts` returns the fact sheet the old code built, with the match as a section dict `{"title": "The match", "league": str, "date": str, "score": str, "status": str}` holding the feed's own values. `arrange` takes the model's angles from `items` and, when there are none, stops at 8 stories. `mark` writes the marker the old `topics.markdown` wrote.
- `shows/sports-daily/prompts.py`: new module, moved from the prompt strings in `tools/write.py` and `tools/story.py`, wording unchanged:

```python
INTRO: str
def topics(items: list[dict]) -> str: ...
def script(facts: dict, language: str, source: dict | None) -> str: ...
```

  `script(facts, "zh", source)` puts the fact sheet and the English `source` script's words into the prompt for adaptation.
- `shows/sports-daily/checks.py`: new module, moved from the limits and descriptions in `tools/story.py` and `tools/book.py`:

```python
CARDS: dict[str, dict]   # keys "title", "stat", "list", "score"; values use the CARDS notation
                         # (a number is a text's most letters, (2, 4, 30) a list, a table an object,
                         # a trailing ? marks an optional name); CARDS["stat"]["big"] == 8
HOOK: int = 34
def problems(script: dict, facts: dict, language: str) -> list[str]: ...
def describe(card: dict, language: str) -> str: ...
```

  `problems` refuses a Chinese set whose `facts` have no `names`, a hook over `HOOK` characters, a `stat` card whose `big` is over `CARDS["stat"]["big"]` characters, and the jogging joke used twice; it keeps every other old check. `describe` returns non-empty text in `"en"` and `"zh"` naming the card's title and its visible values.
- `shows/sports-daily/episodes/**`: as text edits, keeping the rest of each file byte for byte (do not re-serialise the JSON):
  - in the five `script.json` files: rename the segment key `"graphic"` to `"card"` in place; delete any `"games"` key inside a segment; add a top-level `"lang"` (`"en"` for `2026-12-22`, `2026-12-22-man-united`, `2026-12-22-mbapp-s-birthday-double`; `"zh"` for the two `-zh` folders) and a top-level `"end_card"` with the shape of `docs/safe-mode/pilot/script.json`'s `end_card`, carrying that episode's own closing words from its `script.md`;
  - in the five `timing.json` files: rename `"file"` to `"voice_file"`.
  - nothing else changes: no `facts.json`, `script.md` or `.pdf` edit.
- `shows/sports-daily/tests/test_bounce_back_sources.py`: new file. Load the show with `from vdlc_shows import settings` then `SHOW = settings.load(ROOT / "shows" / "sports-daily")`, `sources = SHOW.module("sources")`. Copy the `team`, `board`, `article` and `fake_fetch` helpers from `shows/sports-daily/tests/test_flow.py` into this file (inline JSON builders, not a fixture folder) and extend the scoreboard to twelve events.
- `shows/sports-daily/tests/test_bounce_back_script.py`: new file, loaded the same way with `prompts = SHOW.module("prompts")` and `checks = SHOW.module("checks")`; helpers `episode(name)` returning `(script, facts)` from `episodes/<name>/script.json` and `facts.json`, `with_hook(script, text)`, `with_big(script, text)`, `stat_card(script)` (the card dict that has a `"big"` key), each working on `copy.deepcopy`.
- `shows/sports-daily/tests/test_flow.py`: change only what the reshaped episodes break (assertions that name `graphic`, `file` or `games`); no new coverage of the old code.

**Definition of done:**

- [ ] `shows/sports-daily/tests/test_bounce_back_sources.py`, test `test_show_toml_holds_bounce_backs_values`: behaviour 9. `tomllib.loads(Path("shows/sports-daily/show.toml").read_text())` gives `name == "Bounce Back"`, `host == "Max"`, `prefix == "bounce-back"`, `languages == ["en", "zh"]`, `seconds == [120, 188]`, `voices == {"en": "am_puck", "zh": "zm_yunxi"}`, and non-empty `aloud`, `book["en"]`, `book["zh"]` tables.
- [ ] same file, test `test_items_reads_the_four_marker_shapes_and_ignores_the_rest`: behaviour 12. `made = ["soccer/eng.1:401879204", "soccer/eng.1:team:359", "soccer/eng.1:athlete:123456", "soccer/eng.1:news:98765", "not a marker", "soccer/eng.1:team:"]`; `[item["key"] for item in sources.items(made)] == made[:4]`.
- [ ] same file, test `test_arrange_stops_at_eight_stories_without_the_model`: behaviour 11. `stories = sources.gather(dt.date(2026, 12, 22), fetch=board_of_twelve)`; `assert len(stories) >= 12`; `assert len(sources.arrange(stories, [], [])) == 8`.
- [ ] same file, test `test_the_fact_sheet_has_the_match_section_from_the_feed`: behaviour 10. `facts = sources.facts(stories[0])`; `match = next(s for s in facts["sections"] if s["title"] == "The match")`; `match["league"]`, `match["date"]`, `match["score"]`, `match["status"]` equal the strings the fake feed returned; `"sources"` is in `facts`.
- [ ] same file, test `test_mark_writes_the_story_marker`: the marker `sources.mark(stories[0], facts, "2026-12-22")` starts with `<!-- bounce-back-story `, contains the story key and `2026-12-22`, and ends with ` -->`.
- [ ] `shows/sports-daily/tests/test_bounce_back_script.py`, test `test_the_chinese_prompt_carries_the_fact_sheet_and_the_english_source`: behaviour 13. With `episode("2026-12-22-man-united")` as `source`, `asked = prompts.script(facts, "zh", source)` contains `"The match"` and contains the text of `source["segments"][0]["hook"]`.
- [ ] same file, test `test_a_chinese_set_without_names_is_refused`: behaviour 14. For `2026-12-22-man-united-zh`, `checks.problems(script, facts, "zh") == []`; with `facts` copied minus `"names"`, `checks.problems(script, less, "zh")` is non-empty.
- [ ] same file, test `test_a_hook_of_35_characters_is_a_problem_and_34_is_not`: behaviour 15. `HOOK_34 = "goal " * 6 + "goal"` (34 characters), `HOOK_35 = "goal " * 6 + "goals"` (35); on the segment of `2026-12-22-man-united` that has a `"hook"`, `good = checks.problems(with_hook(script, HOOK_34), facts, lang)` and `bad = checks.problems(with_hook(script, HOOK_35), facts, lang)`, assert `len(bad) == len(good) + 1` and that `good` has no problem naming the hook.
- [ ] same file, test `test_a_stat_big_of_9_characters_is_a_problem_and_8_is_not`: behaviour 16. Same relative-count pattern with `"abcdefgh"` and `"abcdefghi"` in `stat_card(script)["big"]`: `len(bad) == len(good) + 1`.
- [ ] same file, test `test_the_jogging_joke_is_used_once_at_most`: behaviour 17. Take the joke literal the moved check looks for out of `shows/sports-daily/tools/story.py` and put it in the test; with it in one segment `good`, with the same words in two segments `bad`, `len(bad) == len(good) + 1`.
- [ ] same file, test `test_describe_names_every_card_in_both_languages`: behaviour 18. For each name in `checks.CARDS`, take a card of that type out of the committed episodes (the card whose keys match that `CARDS` entry); for `"en"` and `"zh"`, `text = checks.describe(card, language)` is non-empty and contains the card's title value and each visible value as a string.
- [ ] same file, test `test_every_committed_script_uses_the_engines_card_shape`: behaviour 19. For all five `script.json`: `"lang" in script`, `"end_card" in script`, every segment has `"card"`, no segment has `"graphic"` or `"games"`.
- [ ] same file, test `test_every_committed_timing_names_the_voice_file`: behaviour 20. For all five `timing.json`: no entry has `"file"`, every entry has `"voice_file"`.
- [ ] same file, test `test_the_four_later_episodes_pass_the_new_checks`: behaviour 21. For every folder under `shows/sports-daily/episodes/` except `2026-12-22`, `checks.problems(script, facts, script["lang"]) == []`.
- [ ] same file, test `test_the_first_episode_is_refused`: behaviour 22. For `2026-12-22`, `checks.problems(script, facts, script["lang"])` is non-empty. Do not loosen `checks.py` to make this pass or fail.
- [ ] Reviewed by eye in the pull request: the five `script.json`/`timing.json` diffs contain only the `graphic`→`card` rename, the removed `games` keys, the added `lang`/`end_card`, and `file`→`voice_file`.

**Verify:**

```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_sources.py shows/sports-daily/tests/test_bounce_back_script.py -v
# tests/test_flow.py still exists in this phase and is deleted in phase 3
if [ -e shows/sports-daily/tests/test_flow.py ]; then python -m pytest shows/sports-daily/tests/test_flow.py -v; fi
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Phase 3: The stage, and the old code goes
<!-- phase: 3 -->
<!-- targets: shows/sports-daily/stage.py, shows/sports-daily/look.py, shows/sports-daily/install.sh, shows/sports-daily/tests/test_bounce_back_stage.py, shows/sports-daily/tests/test_bounce_back_show.py, shows/sports-daily/README.md, shows/sports-daily/tests/test_flow.py, shows/sports-daily/tools/**, shows/sports-daily/requirements.in, shows/sports-daily/requirements.txt, sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md -->
<!-- frozen: .github/workflows/bounce-back.yml, .github/workflows/bounce-back-tests.yml, shows/sports-daily/show.toml, shows/sports-daily/sources.py, shows/sports-daily/prompts.py, shows/sports-daily/checks.py, shows/sports-daily/episodes/**, shows/sports-daily/tests/conftest.py, shows/sports-daily/tests/test_bounce_back_daily.py, shows/sports-daily/tests/test_bounce_back_sources.py, shows/sports-daily/tests/test_bounce_back_script.py, shows/tech-daily/** -->

**Goal:** the show draws and mixes through the engine's stage, `shows/sports-daily` no longer holds any of the old code, and the hand comparison is written down.

**Changes:**

- `shows/sports-daily/look.py`: new module. Read `shows/tech-daily/look.py` first and keep every public name it has (`font`, `_letters`, `_plain`, `drawable`, `fit`, `wrap`, `fit_lines`, `Pen`, `norbert`, `host_sheet`) so the engine finds the same entry points. Replace the drawing bodies with the ones moved from `shows/sports-daily/tools/book.py` (`font`, `host`, `face`, `_fit_font`, `screen`, `hook_band`, `wrap`, `plain`, `drawable`) and `shows/sports-daily/tools/animate.py` (`font`, `ease`, `lerp`, `stage`, `audience_seats`, `arm`, `draw_max`, `host_sheet`): same font files, sizes, coordinates and colours, so today's pictures come out pixel for pixel.
- `shows/sports-daily/stage.py`: new module. Read `shows/tech-daily/stage.py` first and keep every name it exports and its `from . import look` import. Times come from `vdlc_shows.timing` — `FPS`, `LEAD`, `WALK_OFF`, `END_CARD`, `timeline(script)`, `tokens(text)`, `speech_seconds(line)`, `beat_seconds(beat)` — replacing `tools/book.py`'s `timeline`, `beat_seconds`, `speech_seconds`, `line_seconds` and `apply_timing`, and the pictures come from `look`. The sound is mixed with the same engine call `shows/tech-daily/stage.py` uses, at the engine's -15 LUFS target.
- `shows/sports-daily/install.sh`: delete the last line, `"$@" -r shows/sports-daily/requirements.txt`. Nothing else changes.
- `shows/sports-daily/tests/test_bounce_back_stage.py`: new file, same show loader as phase 2; work on copies of episode folders under `tmp_path` so no committed file or PDF is rewritten.
- `shows/sports-daily/tests/test_bounce_back_show.py`: new file, same show loader; its scans skip `Path(__file__)` so the test does not match itself.
- `shows/sports-daily/README.md`: describe the engine call at the pinned commit and `shows/sports-daily/install.sh`; name no other show.
- `sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md`: new file with a `## Hand comparison` section listing the seven checks against the old code and the saved ESPN answers — topics issues, prompts, fact sheets, markers, 3,000 scripts' verdicts, the spoken words of every committed line, every twelfth frame of the five episodes — each with what was compared and the outcome.
- Deleted: `shows/sports-daily/tools/**`, `shows/sports-daily/requirements.in`, `shows/sports-daily/requirements.txt`, `shows/sports-daily/tests/test_flow.py` (its subjects are the deleted `tools/`; keeping it would keep the old code tested, which the intent forbids).

**Definition of done:**

- [ ] `shows/sports-daily/tests/test_bounce_back_stage.py`, test `test_the_book_keeps_safe_modes_layout_with_this_episodes_words`: behaviour 23. Copy `shows/sports-daily/episodes/2026-12-22-man-united` into `tmp_path` and build its book with the same entry point `shows/tech-daily/tests/test_safe_mode_stage.py` uses (copy that call, point it at the sports copy), then assert the file exists under `tmp_path` and its section order and page furniture are the engine's (the same sequence the Safe Mode book produces) while the hook text and picture count are this episode's own.
- [ ] same file, test `test_the_mixed_sound_sits_between_minus_sixteen_and_minus_fourteen_lufs`: behaviour 24. Reuse the loudness measurement `shows/tech-daily/tests/test_safe_mode_stage.py` uses on its own mix, pointed at the sports show, on paths under `tmp_path`; assert `-16 <= measured <= -14`. No file is left outside `tmp_path`.
- [ ] `shows/sports-daily/tests/test_bounce_back_show.py`, test `test_the_show_folder_holds_the_engine_files_and_no_old_ones`: behaviour 8. All seven of `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `look.py`, `install.sh` exist under `shows/sports-daily`; `shows/sports-daily/tools` does not exist; `requirements.in` and `requirements.txt` do not exist; `settings.load(ROOT / "shows" / "sports-daily").module("stage")` imports (which proves `from . import look` works).
- [ ] same file, test `test_no_test_reads_the_old_code_a_corpus_or_a_fixture_folder`: behaviour 26. Read every `*.py` under `shows/sports-daily/tests/` except `Path(__file__)`, and assert no file contains `tools`, `corpus` or `fixture`.
- [ ] same file, test `test_no_file_of_the_show_names_the_other_show`: behaviour 27. Walk every file under `shows/sports-daily`, skip `Path(__file__)`, skip anything that raises `UnicodeDecodeError` (the PDFs), and assert the text contains neither `tech-daily` nor `safe-mode`.
- [ ] `test -e shows/sports-daily/tests/test_flow.py` is false and `test ! -e shows/sports-daily/requirements.txt` holds, checked by the scan above plus the pull-request file list.
- [ ] `grep -q "## Hand comparison" sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md` succeeds and the section names all seven comparisons.

**Verify:**

```bash
python -m pytest shows/sports-daily/tests/test_bounce_back_stage.py shows/sports-daily/tests/test_bounce_back_show.py -v
grep -q "## Hand comparison" sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md
```

**Attempt budget:** 3 failed attempts, then stop and revise this plan instead of retrying.

## Risks

- **`settings.load` before `stage.py` exists.** Phase 2 calls `settings.load(ROOT / "shows/sports-daily").module("sources")` with no `stage.py` or `look.py` in the folder. If the engine's `load` insists on every module, phase 2's tests error at import. Phase 2's own block catches it at once; the fallback is to load the file with `importlib.util.spec_from_file_location` in the test until phase 3 lands.
- **The four later episodes may fail the moved checks.** Behaviour 21 is a real requirement on `checks.py`, not a formality: a moved limit that is one letter tighter than the old one turns four committed episodes red. Phase 2's `test_the_four_later_episodes_pass_the_new_checks` catches it, and the response is to fix the *port* (the old limit was applied after a different normalisation), never to loosen the check.
- **`2026-12-22` may start passing.** Behaviour 22 wants it refused. Phase 2's `test_the_first_episode_is_refused` catches an accidental pass; it is a finding to report, not something to fix by tightening a limit.
- **`test_flow.py` lives only until phase 3.** Phase 1 and phase 2 blocks guard it with `if [ -e ... ]`, so they still pass once phase 3 deletes it; if the guard is dropped the final re-run of phase 1's block fails on a missing file.
- **PyYAML reads `on:` as `True`.** Every workflow test uses the `trigger()` helper; a test that indexes `doc["on"]` directly fails on phase 1's own block.
- **Phase 3's book and loudness tests depend on Safe Mode's stage test.** The approved facts do not name `stage.py`/`look.py` entry points or the mix call; the block fails loudly at phase 3 if the copied call does not fit the sports show, which is when to revise, not to invent a new engine API.
- **The build-log note can be overwritten.** If the pipeline rewrites `build-log.md` without the `## Hand comparison` section, phase 3's `grep` fails at final verification; the section is appended after any pipeline write.
- **The scans can match themselves.** Behaviour 26 and 27 scans skip `Path(__file__)`; a new test file that mentions `tools` would fail phase 3's block.

## Open questions

- The approved facts do not name the exported entry points of `stage.py` or `look.py`. Assumption: they follow the same-named modules in `shows/tech-daily/` at the pinned engine, and phase 3 copies those names before moving the drawing bodies.
- The exact `[aloud]` entries in `tools/voice.py`, the `TEXT` entries in `tools/book.py`, the rest of `CARDS` beyond `stat.big == 8`, the jogging-joke literal, and each episode's `end_card` words are not shown. Assumption: they move verbatim from those files; the tests assert the tables exist and the limits behave, not their exact wording.
- The design's phase-target list does not name `shows/sports-daily/tests/test_flow.py` for phase 3, nor `sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md` for any phase. Both are added to phase 3: the first because it imports the deleted `tools/` and the intent forbids a test that keeps the old code, the second because intent item 5 and spec behaviour 25 require the note.
- The test workflow's install command is not shown. Assumption: `uv pip install`, as `sdlc.yml` already uses.
- `show.toml` is read with the standard library `tomllib`. Assumption: the verify job runs Python 3.11 or newer.
- "Who may pick" for Bounce Back's current workflow is not shown. Assumption: the existing guard and concurrency block are copied across unchanged in phase 1, and only their presence is asserted.
- Behaviour 9 (`show.toml` values) is proven in `test_bounce_back_sources.py` rather than `test_bounce_back_show.py`, because the file appears in phase 2 and must be proved by that phase's own block.

## Hand back
When every phase is built and its Verify block passes:
1. Create `sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md` with one section per phase, in order. Head each
   one `## Phase <n>: <title>`, then list the files changed, the Verify command
   you ran and its result, and any deviation from this plan (or "none").
2. Commit it and push it to `feature/013-vdlc-shows-piece-7-bounce-back`.

Commit only this plan's targets and `build-log.md`. Leave every other file alone,
including other features' documents under `sdlc/features/`, even for formatting;
verification fails on any file outside the targets.

The pipeline waits for this file. Once it has a section for every phase, it
verifies the whole branch and opens the pull request.

