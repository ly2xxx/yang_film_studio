<!-- sdlc stage=spec model=deepseek-v4.1-flash:cloud from=intent.md,docs/vdlc-shows.md#rules-for-every-piece,docs/vdlc-shows.md#facts-the-plan-must-not-guess,docs/vdlc-shows.md#done,docs/vdlc-shows.md#piece-6@1364c6f -->
## Summary
Safe Mode remains in `shows/tech-daily` and becomes a thin caller of the shared `.vdlc-shows` engine at commit `0327e7c7109b6de179155ee6084d97dfe882e709`. The show supplies its own settings, feeds, prompts, checks, stage and look, while its public contract and pull-request review step stay unchanged. The old `safemode/` package, requirements files and the tests for code now owned by the engine are removed.

## Behaviour
1. Given `.github/workflows/safe-mode.yml`, when it is read, then it has one caller job named `show` using `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`.
2. Given the caller workflow, when its schedule is read, then 18:17 UTC is its only scheduled hour.
3. Given the caller workflow, when its `with` block is read, then it contains `show: shows/tech-daily`, `issue: ${{ inputs.issue }}`, `pick: ${{ inputs.pick }}` and `note: ${{ inputs.note }}`, and the three form values are passed as text, not commands.
4. Given the caller workflow, when its secrets are read, then only `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO` and `MAIL_SERVER` are passed, each by name from the caller to the engine.
5. Given the caller workflow, when any `run:` is inspected, then it contains no `${{ inputs.* }}` and no text a person or the model writes.
6. Given the caller workflow, when its gating and concurrency are compared with the existing Safe Mode caller, then the same who-may-pick rules and the same one-run-at-a-time concurrency rules remain.
7. Given the caller workflow, when its job list is read, then all work is delegated to the reusable workflow, so the run page shows the engine’s stages rather than local Safe Mode steps.
8. Given a successful caller run, when the workflow is inspected, then the caller opens and leaves an episode pull request for review and contains no merge step.
9. Given `shows/tech-daily/install.sh` is called with an installer command, when it runs, then it reads the engine commit from `.github/workflows/safe-mode.yml`, puts the engine into `.vdlc-engine`, and installs the engine’s packages with the supplied command.
10. Given `.github/workflows/safe-mode-tests.yml`, when it is read, then it uses `shows/tech-daily/install.sh` and contains no ffmpeg installation.
11. Given `shows/tech-daily/tests/conftest.py`, when tests import the engine, then it either puts `.vdlc-engine` on `sys.path` or fails with a message telling the reader to run `install.sh`.
12. Given `shows/tech-daily/show.toml`, when it is read, then it holds Safe Mode’s exact values: Safe Mode, Norbert, `safe-mode`, English, 120 to 185 seconds, `min_words` 90, voice `bm_daniel`, `[aloud]` from `SPELLED` and `SAID`, and `[book.en]` from `SOURCES`, `ORIGINAL` and `NOTES`.
13. Given `shows/tech-daily`, when its files are listed, then no `feeds.py`, `voice.py` or `book.py` remains and `sources.py`, `prompts.py`, `checks.py`, `stage.py` and `look.py` exist.
14. Given `sources.read(now=None)`, when feeds contain no usable stories, then it returns an empty list without raising, and warnings go through `vdlc_shows.report.warning`.
15. Given `sources.items(made)`, when `made` contains a story marker, then that story is absent from the returned items.
16. Given `sources.items(made)` with an empty `made`, when it is called, then it returns the available feed items without omitting one.
17. Given `sources.facts(topic)`, when it is called, then it returns the engine’s `sources` and `sections` values and names any feed source that has left the topic.
18. Given `sources.arrange(stories, items, made)` without a model-selected list, when it is called, then it uses Ars Technica items of at least 90 words, newest first, and returns no more than 8 stories.
19. Given the previous episode was tagged `ai`, when `sources.arrange` is called for the next episode, then the first `other` story moves to the top.
20. Given `sources.mark(topic, facts, day)`, when it is called for an AI story, then it returns a marker in the form `<day> ai <keys>`; for any other story it returns `<day> other <keys>`.
21. Given `prompts.topics(items)`, `prompts.script(facts, language, source)` and the issue opening, when their text is compared with the fixed Safe Mode wording, then both prompts and the issue opening are word for word.
22. Given `prompts.topics(items)` with an empty item list, when it is called, then it still returns the Safe Mode topics prompt without raising.
23. Given `checks.CARDS`, `checks.HOOK` and `checks.BORROWED`, when they are read, then the card schema is present, `HOOK` is 40, a hook written in capitals is rejected, and `checks.describe(card, language)` returns the card description.
24. Given `stage.Show` and `look.host_sheet`, when times and drawing are tested, then stage timing comes from `vdlc_shows.timing` and `host_sheet()` returns an image showing every mood.
25. Given `shows/tech-daily/safemode/`, `requirements.in`, `requirements.txt` and the tests for code now owned by the engine, when the repository is inspected, then they are deleted and no test imports `safemode`.
26. Given the moved Safe Mode behavior, when the test suite is listed, then tests remain for `sources.py`, `prompts.py`, `checks.py`, `stage.py` and `look.py`, and no corpus or fixture folder is added.
27. Given `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md`, when it is read, then it records the once-only comparison: 300 topics issues, prompts, fact sheets and markers match; 3,000 good and bad scripts get the same verdict; every twelfth frame of three episodes and both committed PDFs match; and only the intended differences remain.
28. Given the intended differences, when `build-log.md` is read, then it names: the no-model list stops at 8 stories, Norbert’s name is no longer among the names to read, the end card is one line in `script.md`, and scripts say `"lang": "en"`.
29. Given `shows/tech-daily/README.md` and `docs/safe-mode.md`, when they are read, then the README no longer instructs use of the removed `safemode/` package and `docs/safe-mode.md` has a line saying it describes the first build while its text is unchanged.
30. Given the repository’s existing tests, when the full suite runs without network access, secrets or manual steps, then they still pass.

## Interfaces
**`.github/workflows/safe-mode.yml`**
- One job: `show`.
- Job uses: `ly2xxx/.vdlc-shows/.github/workflows/vdlc-github-show.yml@0327e7c7109b6de179155ee6084d97dfe882e709`.
- `with`: `show: shows/tech-daily`, `issue: ${{ inputs.issue }}`, `pick: ${{ inputs.pick }}`, `note: ${{ inputs.note }}`.
- Secrets passed by name: `OLLAMA_API_KEY`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TO`, `MAIL_SERVER`.
- Existing form inputs remain `issue`, `pick`, `note`.

**`.github/workflows/safe-mode-tests.yml`**
- Uses `shows/tech-daily/install.sh`.
- No ffmpeg installation.

**`shows/tech-daily/install.sh`**
```bash
# Usage: bash shows/tech-daily/install.sh <installer command...>
# Reads the engine commit from .github/workflows/safe-mode.yml, populates
# .vdlc-engine, and runs the given installer command for the engine packages.
```

**`shows/tech-daily/tests/conftest.py`**
- Pytest configuration only; it puts `.vdlc-engine` on `sys.path` or fails with a message to run `install.sh`.

**`shows/tech-daily/show.toml`**
- Engine setting keys, with these exact values: `Safe Mode`, `Norbert`, `safe-mode`, English, 120 to 185 seconds, `min_words` 90, voice `bm_daniel`.
- `[aloud]` names `SPELLED` and `SAID`.
- `[book.en]` names `SOURCES`, `ORIGINAL` and `NOTES`.

**`shows/tech-daily/sources.py`**
```python
def read(now: dt.datetime | None = None) -> list[dict]
def items(made: list[str]) -> list[dict]
def facts(topic: dict) -> dict  # contains "sources" and "sections"
def arrange(stories: list[dict], items: list[dict], made: list[str]) -> list[dict]
def mark(topic: dict, facts: dict, day: str) -> str
```

**`shows/tech-daily/prompts.py`**
```python
def topics(items: list[dict]) -> str
def script(facts: dict, language: str, source: str) -> str
# Issue opening: exact Safe Mode text, exported with the engine’s documented name.
```

**`shows/tech-daily/checks.py`**
```python
CARDS: dict
HOOK: int = 40
BORROWED

def problems(script: dict, facts: dict, language: str) -> list[str]
def describe(card: dict, language: str) -> str
```

**`shows/tech-daily/stage.py`**
- Keeps the existing public names from `stage.py`, including:
```python
class Show:
    def __init__(self, script: dict) -> None
    def frame(self, t: float) -> Image.Image
    def stills(self) -> list[Image.Image]
```
- Timing comes from `vdlc_shows.timing`.

**`shows/tech-daily/look.py`**
- Keeps the existing public names from `look.py`, including:
```python
def host_sheet() -> Image.Image
```

**Deleted files**
- `shows/tech-daily/safemode/**`
- `shows/tech-daily/requirements.in`
- `shows/tech-daily/requirements.txt`
- `shows/tech-daily/tests/test_safe_mode_book.py`
- `shows/tech-daily/tests/test_safe_mode_cli.py`
- `shows/tech-daily/tests/test_safe_mode_episode.py`
- `shows/tech-daily/tests/test_safe_mode_feeds.py`
- `shows/tech-daily/tests/test_safe_mode_mail.py`
- `shows/tech-daily/tests/test_safe_mode_numbers.py`
- `shows/tech-daily/tests/test_safe_mode_topics.py`
- `shows/tech-daily/tests/test_safe_mode_voice.py`
- `shows/tech-daily/tests/test_safe_mode_write.py`

**Changed tests**
- `shows/tech-daily/tests/test_safe_mode_daily.py`
- `shows/tech-daily/tests/test_safe_mode_stage.py`
- Added or changed: `shows/tech-daily/tests/test_safe_mode_sources.py`, `shows/tech-daily/tests/test_safe_mode_script.py`, `shows/tech-daily/tests/test_safe_mode_show.py`

## Out of scope
- Building, changing or versioning the `.vdlc-shows` engine; this change only consumes commit `0327e7c7109b6de179155ee6084d97dfe882e709`.
- Piece 7 or migrating Bounce Back to the engine; Bounce Back’s language choices and show behavior are untouched.
- Changing Safe Mode’s public contract: its 18:17 UTC hour, labels, `/pick`, branch names, `<!-- …-story -->` markers, episode folders, file names, script-book look, secrets or variables.
- Touching `.vdlc-films`, `vdlc-book.yml`, the films or the pipeline’s own workflows.
- Adding real-person likeness or voice, committing videos or sound files, or relaxing the facts-only and checked-number rules.
- Freezing any file named in the approved piece-6 design.

## Open questions
- The two watched evenings do not name who watches them; assumed the owner watches the scheduled runs and accepts them before Piece 7. This remains a manual acceptance step outside the automated tests.
- “Both committed PDFs” is assumed to mean the two Safe Mode episode PDFs committed with the pilot, not every PDF in the repository.
- The show README wording is not specified; assumed it keeps the same public description and only replaces instructions for the removed `safemode/` package.
- The exact `show.toml` key names are not shown in Facts; assumed the engine’s documented setting keys hold the values listed above.
- The exact return shapes for `facts(topic)` beyond `sources` and `sections`, the type of `prompts.script`’s `source`, and the export name for the issue opening are not shown in Facts; assumed they follow the engine’s documented contract and `sources.read`’s `list[dict]` item shape.
- The location of `build-log.md` is assumed to be `sdlc/features/012-vdlc-shows-piece-6-safe-mode/build-log.md`.
