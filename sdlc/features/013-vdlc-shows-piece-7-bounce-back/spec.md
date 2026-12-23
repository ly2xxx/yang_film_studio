<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-7@6248ae3 -->
## Summary
Bounce Back moves from its old local tools onto the shared engine at commit `0327e7c7109b6de179155ee6084d97dfe882e709`, called from a short `bounce-back.yml` and implemented by show-local files under `shows/sports-daily/`. The move preserves Bounce Back’s English/Chinese behaviour, settings, markers, episode files and visible output while removing the duplicate code and reshaping the committed episode JSON to the engine’s shape.

## Behaviour
1. Given `.github/workflows/bounce-back.yml`, when parsed as YAML, then it has one job `show` that calls `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`, has the only schedule cron `17 6 * * *`, and contains no step or `run:` block.
2. Given the same workflow, when `on.workflow_dispatch.inputs` is read, then `language` is a choice with options `All`, `English`, `Chinese` in that order and default `All`, and `issue`, `pick`, `note` are string inputs.
3. Given the same workflow, when the `show` job is read, then `with` contains `show: shows/sports-daily` and the four form values `language`, `issue`, `pick`, `note`, and each secret is named as `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`.
4. Given the same workflow, when its job guard and concurrency are read, then the existing who-may-pick guard and concurrency block are still present.
5. Given `shows/sports-daily/install.sh` and a fake `git` plus a recording install command on `PATH`, when the script runs, then it extracts the 40-character commit from `bounce-back.yml`, fetches that commit into `.vdlc-engine`, and runs the install command with `-r .vdlc-engine/requirements.txt`.
6. Given `shows/sports-daily/install.sh` and a `bounce-back.yml` with no full 40-character engine commit, when the script runs, then it exits non-zero and does not run the install command.
7. Given `.github/workflows/bounce-back-tests.yml`, when parsed for run commands, then it invokes `shows/sports-daily/install.sh`, installs `fonts-dejavu-core fonts-liberation fonts-wqy-zenhei`, and contains no ffmpeg install.
8. Given `shows/sports-daily/`, when listed, then it contains `show.toml`, `sources.py`, `prompts.py`, `checks.py`, `stage.py`, `look.py` and `install.sh`, and no `tools/`, `requirements.in` or `requirements.txt`.
9. Given `shows/sports-daily/show.toml`, when loaded as TOML, then `name` is `Bounce Back`, `host` is `Max`, `prefix` is `bounce-back`, `languages` is `["en", "zh"]`, `seconds` is `[120, 188]`, `voices.en` is `am_puck`, `voices.zh` is `zm_yunxi`, and the `aloud`, `book.en` and `book.zh` tables are present.
10. Given a Bounce Back topic with feed data for a match, when `sources.facts(topic)` is called, then the returned `sections` contains a section titled `The match` whose `league`, `date`, `score` and `status` are the feed’s values.
11. Given eligible stories and an empty model-item list, when `sources.arrange(stories, [], made)` is called, then the returned list has at most 8 stories.
12. Given marker payloads of the forms `<path>:<event>`, `<path>:team:<id>`, `<path>:athlete:<id>` and `<path>:news:<id>`, when `sources.items(made)` is called, then each is returned with the same story key and malformed payloads are ignored.
13. Given `prompts.script(facts, "zh", source)` with an English source set, when the returned prompt is inspected, then it contains the fact sheet and the English source text for adaptation.
14. Given a Chinese script whose `facts` have no `names`, when `checks.problems(script, facts, "zh")` is called, then it returns a non-empty list.
15. Given a script whose segment hook has 35 characters, when `checks.problems(script, facts, language)` is called, then it returns a problem; given a 34-character hook, it does not return that problem.
16. Given a `stat` card whose `big` value has 9 characters, when `checks.problems(script, facts, language)` is called, then it returns a problem; given an 8-character `big`, it does not return that problem.
17. Given a script that uses the jogging joke twice, when `checks.problems(script, facts, language)` is called, then it returns a problem; given one use, it does not return that problem.
18. Given each card type in `checks.CARDS`, when `checks.describe(card, "en")` and `checks.describe(card, "zh")` are called, then each returns a non-empty description containing that card’s title and visible values.
19. Given each `script.json` under `shows/sports-daily/episodes/`, when parsed, then no segment contains `graphic` or `games`, every segment contains `card`, and the top level contains `lang` and `end_card`.
20. Given each `timing.json` under `shows/sports-daily/episodes/`, when parsed, then no entry contains `file` and every entry contains `voice_file`.
21. Given the four committed episodes other than `shows/sports-daily/episodes/2026-12-22`, when `checks.problems` is called with each episode’s `script.json`, `facts.json` and `lang`, then it returns `[]`.
22. Given `shows/sports-daily/episodes/2026-12-22`, when `checks.problems` is called with its `script.json`, `facts.json` and `lang`, then it returns a non-empty list.
23. Given a committed sports episode, when its script book is built, then its section order and page furniture match the pinned engine’s Safe Mode book layout and its text and pictures are that episode’s own.
24. Given the mixed audio for a staged sports episode, when integrated loudness is measured offline, then the result is between -16 and -14 LUFS.
25. Given `sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md`, when read, then it contains a note of the hand comparison against the old code and saved ESPN answers for topics issues, prompts, fact sheets, markers, 3,000 scripts’ verdicts, the spoken words of every committed line, and every twelfth frame of the five episodes.
26. Given the tests under `shows/sports-daily/tests/`, when scanned, then none imports or reads `shows/sports-daily/tools`, a corpus folder, or a fixture folder.
27. Given every non-binary file under `shows/sports-daily/`, when scanned, then none contains `tech-daily` or `safe-mode`.
28. Given the repository after the change, when the full test suite runs with the documented install commands, then it exits 0.

## Interfaces
All paths are repository-relative.

`.github/workflows/bounce-back.yml`
- Workflow inputs: `on.workflow_dispatch.inputs.language` is a choice with options `All`, `English`, `Chinese`, default `All`; `on.workflow_dispatch.inputs.issue`, `pick`, `note` are strings.
- Schedule: `on.schedule.cron` is `17 6 * * *`.
- Job `show` calls `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`.
- Job `show.with`: `show`, `language`, `issue`, `pick`, `note`.
- Job `show.secrets`: `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`.

`.github/workflows/bounce-back-tests.yml`
- Calls `bash shows/sports-daily/install.sh ...`; installs `fonts-dejavu-core fonts-liberation fonts-wqy-zenhei`; installs no ffmpeg.

`shows/sports-daily/install.sh`
- Shell interface: `bash shows/sports-daily/install.sh <install-command>...`
- Reads the full engine commit from `.github/workflows/bounce-back.yml`.
- Checks out the engine into `.vdlc-engine`.
- Runs `"$@" -r .vdlc-engine/requirements.txt`.
- During phase 1 only, also installs `shows/sports-daily/requirements.txt`; phase 3 removes that line.

`shows/sports-daily/show.toml`
- `name = "Bounce Back"`
- `host = "Max"`
- `prefix = "bounce-back"`
- `languages = ["en", "zh"]`
- `seconds = [120, 188]`
- `[voices]`: `en = "am_puck"`, `zh = "zm_yunxi"`
- `[aloud]`: entries moved from `shows/sports-daily/tools/voice.py`
- `[book.en]` and `[book.zh]`: entries moved from `TEXT` in `shows/sports-daily/tools/book.py`

`shows/sports-daily/sources.py`
```python
def items(made: list[str]) -> list[dict]: ...
def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]: ...
def facts(topic: dict) -> dict: ...
def mark(topic: dict, facts: dict, day: str) -> str: ...
```

`shows/sports-daily/prompts.py`
```python
INTRO: str
def topics(items: list[dict]) -> str: ...
def script(facts: dict, language: str, source: dict | None) -> str: ...
```

`shows/sports-daily/checks.py`
```python
CARDS: dict[str, dict]  # keys: "title", "stat", "list", "score"; CARDS["stat"]["big"] == 8
HOOK: int = 34
def problems(script: dict, facts: dict, language: str) -> list[str]: ...
def describe(card: dict, language: str) -> str: ...
```

`shows/sports-daily/stage.py`
- The module returned by `settings.show.module("stage")`; its exported names are not named by the approved facts. See Open questions.

`shows/sports-daily/look.py`
- Imported by `stage.py` with `from . import look`; its exported names are not named by the approved facts. See Open questions.

`shows/sports-daily/tests/conftest.py`
- Puts `.vdlc-engine` on `sys.path`, matching `shows/tech-daily/tests/conftest.py`.

Test files added or changed by the three phases:
- `shows/sports-daily/tests/test_bounce_back_daily.py`
- `shows/sports-daily/tests/test_flow.py`
- `shows/sports-daily/tests/test_bounce_back_sources.py`
- `shows/sports-daily/tests/test_bounce_back_script.py`
- `shows/sports-daily/tests/test_bounce_back_stage.py`
- `shows/sports-daily/tests/test_bounce_back_show.py`

`shows/sports-daily/README.md`
- Updated to describe the engine call and `shows/sports-daily/install.sh`.

`sdlc/features/013-vdlc-shows-piece-7-bounce-back/build-log.md`
- Holds the hand-comparison note required by behaviour criterion 25.

## Out of scope
- Changes to the engine or to Safe Mode beyond the piece-7 call; Safe Mode stays in English.
- Changes to `.vdlc-films`, `vdlc-book.yml`, the films, the hours, labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, the script book’s look, the secrets or the variables beyond what the design names.
- New stories, a new look or a new hour for either show.
- Keeping Bounce Back’s old code, requirements files or fixtures.
- Changing the pipeline’s own workflows; they already call `install.sh`.
- A test or corpus that keeps checking new output against the old code.

## Open questions
- “Who may pick” is not shown for Bounce Back’s current workflow; the assumption is that the existing rule is kept unchanged.
- The approved facts do not name the exported entry points of `stage.py` or `look.py`; the assumption is that they follow the same-named Safe Mode modules at the pinned engine.
- The exact `[aloud]` entries from `tools/voice.py` and the exact `[book.en]`/`[book.zh]` entries from `TEXT` in `tools/book.py` are not shown; the assumption is that they move verbatim.
- The remaining `CARDS` field names and limits for `title`, `list` and `score`, beyond `stat.big == 8` and `HOOK == 34`, are not shown; the assumption is that they preserve the old `tools/story.py`/`tools/book.py` limits except where the design names a change.
- The test workflow’s exact install command (`pip install` or `uv pip install`) is not shown; the assumption is `pip install`, matching the existing test workflow style.
- “No other line changes” in the committed episode JSON can only be confirmed in review; the automated checks cover the named key changes and the four-pass/one-refused rule.
